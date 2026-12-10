"""Scenario Lab & Agent Council router: presets, model, simulate, council stream (design sections 1–2).

Reuses the shared ``main.limiter`` (no second Limiter instance). ``main.py``
imports ``lab_router`` after its ``limiter`` definition so the import resolves
in both package and top-level ``uvicorn main:app`` modes.
"""

from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

try:
    from ..main import limiter
except ImportError:  # top-level ``main`` module (uvicorn main:app from backend/)
    from main import limiter

try:
    from .council import run_council
    from .scenario import ScenarioInput, get_presets, model_description, simulate
except ImportError:  # running with backend/mansoub/ itself on sys.path
    from council import run_council
    from scenario import ScenarioInput, get_presets, model_description, simulate

lab_router = APIRouter()

_STREAM_END = object()


@lab_router.get("/api/v1/lab/presets")
@limiter.limit("60/minute")
async def lab_presets(request: Request) -> dict[str, Any]:
    """Return the four built-in Scenario Lab presets (design section 1.4)."""
    return {"presets": await asyncio.to_thread(get_presets)}


@lab_router.get("/api/v1/lab/model")
@limiter.limit("60/minute")
async def lab_model(request: Request) -> dict[str, Any]:
    """Parameter defaults, bounds and provenance for the Lab panel (ui-polish design section 6)."""
    return await asyncio.to_thread(model_description)


@lab_router.post("/api/v1/lab/simulate")
@limiter.limit("120/minute")  # the Lab auto-simulates 300 ms after each edit; the engine runs in ms
async def lab_simulate(request: Request, payload: ScenarioInput) -> dict[str, Any]:
    """Run the deterministic multi-hazard flood engine only (design section 1)."""
    return await asyncio.to_thread(simulate, payload)


@lab_router.post("/api/v1/lab/council")
@limiter.limit("6/minute")
async def lab_council(request: Request, payload: ScenarioInput) -> StreamingResponse:
    """Stream a bounded five-agent council session as NDJSON (design section 2.5)."""
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[Any] = asyncio.Queue()
    cancel_event = threading.Event()

    def _producer() -> None:
        saw_done = False
        try:
            for event in run_council(payload, cancel_event=cancel_event):
                if cancel_event.is_set():
                    break
                if event.get("type") == "done":
                    saw_done = True
                loop.call_soon_threadsafe(queue.put_nowait, event)
        except Exception as exc:  # noqa: BLE001 — stream boundary emits error+done instead of crashing thread
            if not cancel_event.is_set():
                loop.call_soon_threadsafe(
                    queue.put_nowait,
                    {"type": "error", "message": f"council failed: {type(exc).__name__}"},
                )
                if not saw_done:
                    loop.call_soon_threadsafe(queue.put_nowait, {"type": "done"})
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, _STREAM_END)

    worker = threading.Thread(target=_producer, daemon=True)
    worker.start()

    async def _ndjson_stream() -> AsyncIterator[str]:
        try:
            while True:
                if await request.is_disconnected():
                    cancel_event.set()
                    break
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=0.5)
                except TimeoutError:
                    continue
                if item is _STREAM_END:
                    break
                yield json.dumps(item, ensure_ascii=False) + "\n"
        finally:
            cancel_event.set()

    return StreamingResponse(
        _ndjson_stream(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
