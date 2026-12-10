from dataclasses import asdict, dataclass, replace
from graphlib import CycleError

import pytest

from backend.resilyx.recovery import (
    Assignment,
    Crew,
    Plan,
    PlanningProblem,
    RepairAction,
    ServiceOutcome,
    cairo_problem,
    compare,
    repair_windows,
    score_plan,
    validate_plan,
)
from backend.resilyx.simulation import (
    RepairWindow,
    direct_outages,
    load_scenario,
    simulate,
)


def action(
    action_id: str,
    cost: int = 3,
    repair: int = 5,
    priority: int = 1,
    prerequisites: tuple[str, ...] = (),
) -> RepairAction:
    return RepairAction(
        id=action_id,
        asset_id=f"synthetic-{action_id}",
        required_skill="toy",
        crew_count=1,
        repair_minutes=repair,
        travel_minutes=0,
        cost=cost,
        materials=(("kit", 1),),
        opens_minute=0,
        closes_minute=30,
        priority=priority,
        prerequisites=prerequisites,
    )


def problem(*actions: RepairAction, budget: int = 6) -> PlanningProblem:
    return PlanningProblem(
        actions=actions,
        crews=(Crew("c1", ("toy",), 0, 30),),
        budget=budget,
        inventory=(("kit", 2),),
        horizon_minutes=30,
    )


def assignment(action_id: str, start: int, finish: int, crew_id: str = "c1") -> Assignment:
    return Assignment(action_id, (crew_id,), start, finish)


def outcome(downtime: float) -> ServiceOutcome:
    return ServiceOutcome(downtime, restored_count=1, offline_count=0)


def test_nominal_search_beats_priority_greedy_on_hand_solved_instance():
    inputs = problem(action("a", cost=6, repair=20, priority=3), action("b"), action("c"))
    weights = {"a": 8, "b": 6, "c": 6}

    def scorer(plan, _draw):
        savings = sum(weights[item.action_id] * (30 - item.finish_minute) for item in plan.assignments)
        return outcome(600 - savings)

    b1, b2, b3, b4 = compare(inputs, scorer, (1, 2), tool_call_budget=4, llm_call_budget=5)
    assert [item.strategy for item in (b1, b2, b3, b4)] == ["B1", "B2", "B3", "B4"]
    assert b1.plan == Plan((assignment("a", 0, 20),))
    assert b1.metrics.weighted_downtime == 520
    assert b2.solver_status == "optimal"
    assert b2.plan == Plan((assignment("b", 0, 5), assignment("c", 5, 10)))
    assert b2.metrics.weighted_downtime == 330
    assert b2.metrics.crew_minutes == 10
    assert b2.metrics.cost == 6
    assert b3.plan == b2.plan
    assert b4.execution_mode == "deterministic_single_agent_fallback"
    assert b4.llm_calls == b4.llm_tokens == 0
    assert b4.llm_call_budget == 5
    assert 0 < b4.tool_calls <= b4.tool_call_budget == 4
    for item in (b1, b2, b3, b4):
        assert item.status == "FEASIBLE"
        assert item.planning_ms >= 0
        assert validate_plan(inputs, item.plan).feasible


def test_robust_selection_uses_common_draws_and_minimizes_worst_decile():
    inputs = problem(action("a"), action("b"), budget=3)
    draws = tuple(range(10))
    observations = {}

    def scorer(plan, draw):
        selected = plan.assignments[0].action_id
        observations.setdefault(selected, set()).add(draw)
        return outcome((100 if draw == 0 else 10) if selected == "a" else 25)

    _, nominal, robust, _ = compare(inputs, scorer, draws)
    assert nominal.plan.assignments[0].action_id == "a"
    assert nominal.metrics.weighted_downtime == 10
    assert nominal.metrics.mean_downtime == 19
    assert nominal.metrics.worst_decile_downtime == 100
    assert robust.plan.assignments[0].action_id == "b"
    assert robust.metrics.worst_decile_downtime == 25
    assert observations == {"a": {None, *draws}, "b": {None, *draws}}


@pytest.mark.parametrize(
    ("kind", "expected"),
    [
        ("budget", "BUDGET"),
        ("material", "MATERIALS:kit"),
        ("skill", "CREW_SKILL:c1:a"),
        ("unavailable", "CREW_AVAILABILITY:c1:a"),
        ("overlap", "CREW_OVERLAP:c1"),
        ("duration", "INVALID_DURATION:a"),
        ("access", "ACCESS_WINDOW:a"),
        ("precedence", "PREREQUISITE:b"),
        ("crew_quantity", "CREW_COUNT:a"),
        ("crew_unknown", "UNKNOWN_CREW:c2"),
        ("unknown_action", "UNKNOWN_ACTION:missing"),
        ("duplicate_action", "DUPLICATE_ACTION"),
        ("noninteger_time", "INVALID_TIME:a"),
        ("grid", "START_GRID:a"),
        ("horizon", "HORIZON:b"),
    ],
)
def test_independent_validator_rejects_constraint_mutation(kind, expected):
    first = action("a")
    second = action("b", prerequisites=("a",))
    inputs = problem(first, second)
    valid = Plan((assignment("a", 0, 5), assignment("b", 5, 10)))
    assert validate_plan(inputs, valid).feasible
    mutated = valid
    if kind == "budget":
        inputs = replace(inputs, budget=5)
    elif kind == "material":
        inputs = replace(inputs, inventory=(("kit", 1),))
    elif kind == "skill":
        inputs = replace(inputs, crews=(Crew("c1", ("other",), 0, 30),))
    elif kind == "unavailable":
        inputs = replace(inputs, crews=(Crew("c1", ("toy",), 5, 30),))
    elif kind == "overlap":
        mutated = Plan((valid.assignments[0], assignment("b", 0, 5)))
    elif kind == "duration":
        mutated = Plan((assignment("a", 0, 3), valid.assignments[1]))
    elif kind == "access":
        inputs = replace(inputs, actions=(replace(first, opens_minute=5), second))
    elif kind == "precedence":
        mutated = Plan((valid.assignments[1],))
    elif kind == "crew_quantity":
        mutated = Plan((replace(valid.assignments[0], crew_ids=("c1", "c1")), valid.assignments[1]))
    elif kind == "crew_unknown":
        mutated = Plan((assignment("a", 0, 5, "c2"), valid.assignments[1]))
    elif kind == "unknown_action":
        mutated = Plan((assignment("missing", 0, 5), valid.assignments[1]))
    elif kind == "duplicate_action":
        mutated = Plan((*valid.assignments, valid.assignments[0]))
    elif kind == "noninteger_time":
        mutated = Plan((replace(valid.assignments[0], finish_minute=5.0), valid.assignments[1]))
    elif kind == "grid":
        mutated = Plan((assignment("a", 1, 6), valid.assignments[1]))
    else:
        inputs = replace(inputs, horizon_minutes=9)
    validation = validate_plan(inputs, mutated)
    assert not validation.feasible
    assert expected in validation.violations


def test_invalid_catalog_rejects_unknown_prerequisites_and_cycles():
    with pytest.raises(ValueError, match="Unknown prerequisite"):
        problem(action("a", prerequisites=("missing",)))
    with pytest.raises(CycleError):
        problem(action("a", prerequisites=("b",)), action("b", prerequisites=("a",)))


def test_no_crews_or_budget_returns_four_explained_empty_candidates():
    inputs = replace(problem(action("a"), budget=0), crews=())
    for result in compare(inputs, lambda *_: pytest.fail("evaluated infeasible plan"), (1,)):
        assert result.status == "NO_FEASIBLE_PLAN_FOUND"
        assert result.reasons == ("NO_CREWS", "INSUFFICIENT_BUDGET")
        assert result.plan is None and result.metrics is None


def test_search_limit_cannot_claim_optimality_or_certify_no_feasible_schedule():
    inputs = problem(action("a"))
    _, nominal, robust, _ = compare(inputs, lambda *_: outcome(1), (1,), max_search_states=1)
    for result in (nominal, robust):
        assert result.status == "NO_FEASIBLE_PLAN_FOUND"
        assert result.solver_status == "search_limit"
        assert result.reasons == ("SEARCH_LIMIT_REACHED",)
        assert result.states_examined == 1


@dataclass(frozen=True)
class DirectOutage:
    asset_id: str
    minute: int


def test_cairo_adapter_assigns_travel_before_repair_and_serializes():
    inputs = cairo_problem(
        direct_outages=(DirectOutage("SYN-ENE-A", 10), DirectOutage("SYN-ENE-B", 20)),
        budget=180,
        crew_count=1,
        horizon_minutes=60,
    )
    plan = Plan((assignment("repair-SYN-ENE-A", 10, 40, "crew-1"),))
    assert validate_plan(inputs, plan).feasible
    assert asdict(repair_windows(inputs, plan)[0]) == {
        "asset_id": "SYN-ENE-A",
        "starts_minute": 20,
        "ends_minute": 40,
    }
    assert score_plan(inputs, plan, lambda *_: outcome(2), (1,)).crew_minutes == 30
    with pytest.raises(ValueError, match="Infeasible recovery plan"):
        score_plan(inputs, Plan(), lambda *_: pytest.fail("evaluated invalid schedule"), (1,))


def test_cairo_schedules_score_through_the_simulator():
    pack = load_scenario()
    inputs = cairo_problem(
        direct_outages=direct_outages(pack, "medium"),
        budget=170,
        crew_count=1,
        horizon_minutes=180,
    )

    def scorer(plan, draw):
        trace = simulate(
            pack,
            severity="medium",
            seed=77 if draw is None else draw,
            horizon_minutes=inputs.horizon_minutes,
            repairs=tuple(RepairWindow(**asdict(window)) for window in repair_windows(inputs, plan)),
            backup_profile="reference" if draw is None else "short",
        )
        return ServiceOutcome(trace.weighted_downtime, trace.restored_count, trace.offline_count)

    greedy, nominal, robust, single = compare(inputs, scorer, (78, 79))
    assert nominal.metrics.weighted_downtime < greedy.metrics.weighted_downtime
    assert nominal.metrics.restored_count > 0
    for result in (greedy, nominal, robust, single):
        assert result.metrics == score_plan(inputs, result.plan, scorer, (78, 79))
