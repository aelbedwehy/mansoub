"""Small OpenAI-compatible LLM gateway (design section 2).

Configuration comes only from the environment: ``LLM_API_KEY`` and
``LLM_MODEL`` must both be set, otherwise every call raises
``LLMUnavailable``. The API key is never logged.
"""

import hashlib
import json
import os
import time

import httpx

_PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_PACKAGE_DIR))

DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
CACHE_DIR = os.path.join(_REPO_ROOT, "data", "llm_cache")


class LLMUnavailable(Exception):
    """Raised when the LLM cannot be used (missing config, error, timeout, cache miss)."""


def llm_configured() -> bool:
    """True when ``LLM_MODEL`` is set and either ``LLM_API_KEY`` is set or
    ``LLM_CACHE_MODE=replay`` (replay never calls the network, so needs no key)."""
    if not os.getenv("LLM_MODEL", "").strip():
        return False
    replay = os.getenv("LLM_CACHE_MODE", "off").strip().lower() == "replay"
    return replay or bool(os.getenv("LLM_API_KEY", "").strip())


def _cache_key(model: str, messages: list, tools, json_mode: bool) -> str:
    payload = json.dumps(
        {"model": model, "messages": messages, "tools": tools, "json_mode": json_mode},
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _cache_paths(key: str) -> list:
    return [os.path.join(CACHE_DIR, f"{key}.json"), os.path.join(CACHE_DIR, "demo", f"{key}.json")]


def chat_with(
    base_url: str,
    api_key: str,
    model: str,
    messages: list,
    tools=None,
    json_mode: bool = False,
    timeout_s: float | None = None,
    headers: dict | None = None,
) -> dict:
    """POST one chat-completion request using explicit endpoint/model/key settings.

    Reuses ``_cache_key(model, messages, tools, json_mode)`` and ``LLM_CACHE_MODE``
    (``off`` | ``record`` | ``replay``). Extra ``headers`` never enter the cache
    key and ``api_key`` is never logged.
    """
    model = (model or "").strip()
    if not model:
        raise LLMUnavailable("LLM model is not configured")
    base = (base_url or DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL
    if timeout_s is None:
        try:
            timeout_s = float(os.getenv("LLM_TIMEOUT_S", "20"))
        except ValueError:
            timeout_s = 20.0
    mode = os.getenv("LLM_CACHE_MODE", "off").strip().lower()
    key = _cache_key(model, messages, tools, json_mode)

    if mode == "replay":
        for path in _cache_paths(key):
            if os.path.isfile(path):
                print(f"[INFO] llm replay model={model} key={key}")
                with open(path, encoding="utf-8") as fh:
                    return json.load(fh)
        raise LLMUnavailable(f"replay cache miss for key {key}")

    clean_key = (api_key or "").strip()
    if not clean_key:
        raise LLMUnavailable("LLM API key is not configured")

    url = base.rstrip("/") + "/chat/completions"
    payload: dict = {"model": model, "messages": messages}
    if tools is not None:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    req_headers: dict[str, str] = {}
    if headers:
        for hkey, hval in headers.items():
            if str(hkey).lower() != "authorization":
                req_headers[str(hkey)] = str(hval)
    req_headers["Authorization"] = "Bearer " + clean_key

    started = time.monotonic()
    try:
        with httpx.Client(timeout=timeout_s) as client:
            response = client.post(
                url,
                json=payload,
                headers=req_headers,
            )
    except Exception as exc:
        print(f"[WARNING] llm request failed model={model} error={type(exc).__name__}")
        raise LLMUnavailable(f"LLM request failed: {type(exc).__name__}") from exc
    latency_ms = int((time.monotonic() - started) * 1000)
    print(f"[INFO] llm response model={model} status={response.status_code} latency_ms={latency_ms}")
    if response.status_code != 200:
        raise LLMUnavailable(f"LLM returned status {response.status_code}")
    try:
        data = response.json()
    except Exception as exc:
        raise LLMUnavailable("LLM returned invalid JSON") from exc

    if mode == "record":
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(_cache_paths(key)[0], "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
    return data


def chat(messages: list, tools=None, json_mode: bool = False, timeout_s: float | None = None) -> dict:
    """POST one chat-completion request and return the response JSON.

    ``timeout_s`` overrides ``LLM_TIMEOUT_S`` for this call (callers pass the
    time left on a shared deadline). It never enters the cache key.

    Raises ``LLMUnavailable`` when the LLM is not configured, on any
    non-200 status, timeout, or invalid JSON, and on a ``replay`` cache miss.
    """
    model = os.getenv("LLM_MODEL", "").strip()
    if not llm_configured():
        raise LLMUnavailable("LLM is not configured (need LLM_API_KEY and LLM_MODEL)")
    base = os.getenv("LLM_BASE_URL", DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL
    api_key = os.getenv("LLM_API_KEY", "").strip()
    return chat_with(
        base_url=base,
        api_key=api_key,
        model=model,
        messages=messages,
        tools=tools,
        json_mode=json_mode,
        timeout_s=timeout_s,
    )
