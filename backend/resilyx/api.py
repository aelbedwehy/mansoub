"""API for the bounded, fictional RESILYX exercise."""

import json
import os
from dataclasses import asdict
from datetime import UTC, datetime
from hashlib import sha256
from math import ceil
from random import Random
from statistics import mean
from uuid import NAMESPACE_URL, uuid5

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from slowapi import Limiter
from slowapi.util import get_remote_address

from .recovery import (
    ServiceOutcome,
    cairo_problem,
    compare,
    repair_windows,
    validate_plan,
)
from .review import review_plans
from .simulation import (
    SIMULATION_VERSION,
    BackupProfile,
    RepairWindow,
    Severity,
    direct_outages,
    load_scenario,
    simulate,
)

router = APIRouter(prefix="/api/v1/resilyx", tags=["RESILYX"])
limiter = Limiter(key_func=get_remote_address)

ENGINE_VERSION = "cairo-resilyx-1"
SAMPLE_COUNT = 10
DEFAULTS = {"severity": "high", "seed": 2026, "horizon_minutes": 1440, "budget": 200, "crews": 1,
            "backup_profile": "reference"}
LIMITS = {"severity": ["low", "medium", "high"], "seed": [0, 2**32 - 1],
          "horizon_minutes": [60, 1440], "budget": [0, 1000], "crews": [0, 3],
          "backup_profile": ["reference", "short"]}
ASSUMPTIONS = [
    {"id": "scenario", "data_class": "synthetic",
     "label_ar": "تمرين بحثي في نطاق تخيلي بالقاهرة الكبرى. كل المنشآت والاعتماديات والمواقع تخيلية.",
     "label": "Research exercise in a fictional Greater Cairo area. Assets, dependencies and locations are synthetic."},
    {"id": "backup-assumptions", "data_class": "synthetic",
     "label_ar": "مدد الاحتياط متغيرة داخل النموذج. المقارنة تستخدم نفس العينات لكل الخطط.",
     "label": "Modeled backup durations vary. Schedules are compared on the same sampled assumptions."},
    {"id": "constraints", "data_class": "synthetic",
     "label_ar": "الميزانية والفرق وأوقات الطرق والإصلاح وحدات محاكاة للمراجعة البشرية.",
     "label": "Budgets, crews, travel and repair times are exercise values for human-reviewed decision support."},
    {"id": "baseline", "data_class": "derived",
     "label_ar": "أثر الخدمة هو مجموع دقائق التعطّل بعد ترجيحها بأوزان خدمات تخيلية.",
     "label": "Service impact is the sum of interruption minutes weighted by synthetic service weights."},
    {"id": "local-operational-data", "data_class": "unknown", "value": None,
     "label_ar": "السعات والتشغيل الفعلي للبنية التحتية خارج بيانات التمرين.",
     "label": "Actual operating and capacity values for local infrastructure are unknown in this exercise."},
]


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    scenario_id: str = Field(min_length=1, max_length=80)
    severity: Severity
    seed: int = Field(ge=0, le=2**32 - 1)
    horizon_minutes: int = Field(ge=60, le=1440)
    budget: int = Field(ge=0, le=1000)
    crews: int = Field(ge=0, le=3)
    backup_profile: BackupProfile = "reference"


@router.get("/scenarios")
def scenarios():
    pack = load_scenario()
    scenario = pack.model_dump(mode="json")
    scenario["scenario_id"] = scenario.pop("id")
    scenario.update(defaults=DEFAULTS, limits=LIMITS, assumptions=ASSUMPTIONS)
    return {"scenarios": [scenario]}


def _draws(seed: int, split: str) -> tuple[int, ...]:
    """Derive disjoint uncertainty streams from the reproducible seed."""
    stream = Random(sha256(f"{ENGINE_VERSION}:{seed}:{split}".encode()).digest())
    return tuple(stream.getrandbits(31) * 2 + (split == "holdout") for _ in range(SAMPLE_COUNT))


def _held_out(plan, scorer, draws):
    values = [scorer(plan, draw).weighted_downtime for draw in draws]
    adverse = sorted(values, reverse=True)[:ceil(len(values) / 10)]
    return {"samples": len(values), "mean_downtime": round(mean(values), 2),
            "worst_decile_downtime": round(mean(adverse), 2)}


def _strategy_payload(result, problem, scorer, held_out_draws):
    payload = asdict(result)
    payload["held_out_metrics"] = None
    if result.plan is not None:
        windows = repair_windows(problem, result.plan)
        payload["plan"]["assignments"] = [
            {**assignment, "asset_id": window.asset_id, "repair_starts_minute": window.starts_minute}
            for assignment, window in zip(payload["plan"]["assignments"], windows, strict=True)
        ]
        payload["held_out_metrics"] = _held_out(result.plan, scorer, held_out_draws)
    return payload


@router.post("/runs")
@limiter.limit("12/minute")
def run_scenario(request: Request, inputs: RunRequest):
    pack = load_scenario()
    if inputs.scenario_id != pack.id:
        raise HTTPException(status_code=422, detail="Unknown RESILYX scenario")

    def replay(repairs=(), draw=None):
        profile = inputs.backup_profile
        if draw is not None and draw & 2:
            profile = "short"
        return simulate(pack, severity=inputs.severity, seed=inputs.seed if draw is None else draw,
                        horizon_minutes=inputs.horizon_minutes, repairs=repairs, backup_profile=profile)

    baseline = replay()
    problem = cairo_problem(direct_outages=direct_outages(pack, inputs.severity), budget=inputs.budget,
                            crew_count=inputs.crews, horizon_minutes=inputs.horizon_minutes)

    def replay_plan(plan, draw=None):
        windows = tuple(RepairWindow(**asdict(window)) for window in repair_windows(problem, plan))
        return replay(windows, draw)

    def scorer(plan, draw):
        simulated = replay_plan(plan, draw)
        return ServiceOutcome(simulated.weighted_downtime, simulated.restored_count, simulated.offline_count)

    beliefs = _draws(inputs.seed, "belief")
    held_out = _draws(inputs.seed, "holdout")
    strategies = compare(problem, scorer, beliefs)
    review = review_plans(
        strategies,
        direct_evidence=tuple(event.id for event in baseline.timeline if event.cause_event_id is None),
        dependency_evidence=tuple(edge.id for edge in pack.dependencies),
        horizon_minutes=inputs.horizon_minutes, budget=inputs.budget, crews=inputs.crews,
    )
    decision = review.events[-1]
    selection = {"strategy_id": None, "status": "NO_FEASIBLE_PLAN_FOUND", "reason": decision.summary,
                 "reason_ar": decision.summary_ar, "feasibility": None, "timeline": [], "asset_states": {}}
    if review.winner is not None:
        winning_plan = review.winner.plan
        check = validate_plan(problem, winning_plan)
        if not check.feasible:
            raise RuntimeError("The selected schedule failed independent validation")
        planned = replay_plan(winning_plan).model_dump(mode="json")
        selection.update(strategy_id=review.winner.strategy, status="FEASIBLE", feasibility=asdict(check),
                         timeline=planned["timeline"], asset_states=planned["asset_states"])

    normalized = inputs.model_dump()
    identity = json.dumps([ENGINE_VERSION, SIMULATION_VERSION, pack.dataset_sha256, normalized], sort_keys=True)
    unplanned = baseline.model_dump(mode="json")
    return {
        "run_id": str(uuid5(NAMESPACE_URL, identity)), "scenario_id": pack.id,
        "dataset_version": pack.dataset_version, "dataset_sha256": pack.dataset_sha256,
        "seed": inputs.seed, "input": normalized, "timeline": unplanned["timeline"],
        "asset_states": unplanned["asset_states"],
        "baseline_metrics": {key: unplanned[key] for key in ("weighted_downtime", "offline_count", "restored_count")},
        "strategies": [_strategy_payload(result, problem, scorer, held_out) for result in strategies],
        "agent_events": [asdict(event) for event in review.events], "selection": selection,
        "manifest": {"engine_version": ENGINE_VERSION, "simulation_version": SIMULATION_VERSION,
                     "data_class": "synthetic", "assumptions": ASSUMPTIONS,
                     "belief_seeds": beliefs, "holdout_seeds": held_out, "llm_mode": "fallback",
                     "schedule_grid_minutes": 5, "assessment": "synthetic research exercise",
                     "generated_at": datetime.now(UTC).isoformat(),
                     "code_commit": os.getenv("APP_COMMIT") or None},
    }
