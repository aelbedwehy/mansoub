"""Constrained recovery planning for the fictional Cairo service fixture."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from graphlib import TopologicalSorter
from itertools import combinations, islice, pairwise
from math import isfinite
from statistics import fmean
from time import perf_counter
from typing import Protocol


@dataclass(frozen=True, slots=True)
class RepairAction:
    id: str
    asset_id: str
    required_skill: str
    crew_count: int
    repair_minutes: int
    travel_minutes: int
    cost: int
    materials: tuple[tuple[str, int], ...]
    opens_minute: int
    closes_minute: int
    priority: int
    prerequisites: tuple[str, ...] = ()
    data_class: str = "synthetic"
    source: str = "fictional recovery catalog"

    @property
    def duration_minutes(self) -> int:
        return self.travel_minutes + self.repair_minutes


@dataclass(frozen=True, slots=True)
class Crew:
    id: str
    skills: tuple[str, ...]
    available_from: int
    available_until: int


@dataclass(frozen=True, slots=True)
class PlanningProblem:
    actions: tuple[RepairAction, ...]
    crews: tuple[Crew, ...]
    budget: int
    inventory: tuple[tuple[str, int], ...]
    horizon_minutes: int
    step_minutes: int = 5

    def __post_init__(self) -> None:
        if self.budget < 0 or self.horizon_minutes < 1 or self.step_minutes < 1:
            raise ValueError("Budget must be nonnegative and horizon and time step must be positive")
        action_ids = {action.id for action in self.actions}
        if len(action_ids) != len(self.actions):
            raise ValueError("Duplicate recovery action")
        if len({crew.id for crew in self.crews}) != len(self.crews):
            raise ValueError("Duplicate crew")
        _check_materials(self.inventory)
        for action in self.actions:
            if (
                action.crew_count < 1
                or action.repair_minutes < 1
                or action.travel_minutes < 0
                or action.cost < 0
                or action.opens_minute < 0
                or action.opens_minute > action.closes_minute
                or action.data_class != "synthetic"
                or not action.source
                or not action.required_skill
            ):
                raise ValueError(f"Invalid synthetic recovery action {action.id}")
            if not action_ids.issuperset(action.prerequisites):
                raise ValueError(f"Unknown prerequisite for {action.id}")
            _check_materials(action.materials)
        for crew in self.crews:
            if crew.available_from < 0 or crew.available_from > crew.available_until:
                raise ValueError(f"Invalid availability for {crew.id}")
        tuple(TopologicalSorter({action.id: action.prerequisites for action in self.actions}).static_order())


def _check_materials(materials: tuple[tuple[str, int], ...]) -> None:
    if len(dict(materials)) != len(materials) or any(amount < 0 for _, amount in materials):
        raise ValueError("Material amounts must be nonnegative and each material must be listed once")


@dataclass(frozen=True, slots=True)
class Assignment:
    action_id: str
    crew_ids: tuple[str, ...]
    start_minute: int
    finish_minute: int


@dataclass(frozen=True, slots=True)
class Plan:
    assignments: tuple[Assignment, ...] = ()


@dataclass(frozen=True, slots=True)
class RepairWindowData:
    asset_id: str
    starts_minute: int
    ends_minute: int


@dataclass(frozen=True, slots=True)
class Validation:
    feasible: bool
    violations: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ServiceOutcome:
    weighted_downtime: float
    restored_count: int
    offline_count: int


Scorer = Callable[[Plan, int | None], ServiceOutcome]


@dataclass(frozen=True, slots=True)
class PlanMetrics:
    weighted_downtime: float
    mean_downtime: float
    worst_decile_downtime: float
    restored_count: int
    offline_count: int
    cost: int
    crew_minutes: int
    objective_unit: str = "weighted_service_minutes"


@dataclass(frozen=True, slots=True)
class PlanResult:
    strategy: str
    status: str
    solver_status: str
    plan: Plan | None
    metrics: PlanMetrics | None
    reasons: tuple[str, ...]
    violations: tuple[str, ...]
    planning_ms: float
    execution_mode: str
    llm_calls: int
    llm_tokens: int
    llm_call_budget: int
    tool_calls: int
    tool_call_budget: int | None
    states_examined: int | None


class _DirectOutage(Protocol):
    @property
    def asset_id(self) -> str: ...

    @property
    def minute(self) -> int: ...


def cairo_problem(
    *,
    direct_outages: Iterable[_DirectOutage],
    budget: int,
    crew_count: int,
    horizon_minutes: int,
) -> PlanningProblem:
    """Build a scenario-specific action catalog using only synthetic resource assumptions."""
    if not 0 <= crew_count <= 3:
        raise ValueError("Synthetic Cairo crew count must be between 0 and 3")
    attributes = {
        "SYN-ENE-A": (20, 10, 100, 2),
        "SYN-ENE-B": (10, 5, 65, 3),
    }
    actions = []
    for outage in direct_outages:
        if outage.asset_id not in attributes or outage.minute >= horizon_minutes:
            continue
        repair, travel, cost, priority = attributes[outage.asset_id]
        actions.append(
            RepairAction(
                id=f"repair-{outage.asset_id}",
                asset_id=outage.asset_id,
                required_skill="synthetic-energy",
                crew_count=1,
                repair_minutes=repair,
                travel_minutes=travel,
                cost=cost,
                materials=(("synthetic-repair-kit", 1),),
                opens_minute=outage.minute,
                closes_minute=min(horizon_minutes, outage.minute + 60),
                priority=priority,
            )
        )
    crews = tuple(
        Crew(f"crew-{index + 1}", ("synthetic-energy",), 0, horizon_minutes)
        for index in range(crew_count)
    )
    return PlanningProblem(tuple(actions), crews, budget, (("synthetic-repair-kit", 2),), horizon_minutes)


def validate_plan(problem: PlanningProblem, plan: Plan) -> Validation:
    """Check a submitted schedule independently of candidate generation and scoring."""
    if not plan.assignments:
        return Validation(False, ("EMPTY_PLAN",))
    actions = {action.id: action for action in problem.actions}
    crews = {crew.id: crew for crew in problem.crews}
    booked: dict[str, list[tuple[int, int]]] = {crew.id: [] for crew in problem.crews}
    finishes = {
        assignment.action_id: assignment.finish_minute
        for assignment in plan.assignments
        if type(assignment.finish_minute) is int
    }
    materials: dict[str, int] = {}
    spent = 0
    violations = []
    if len({assignment.action_id for assignment in plan.assignments}) != len(plan.assignments):
        violations.append("DUPLICATE_ACTION")

    for assignment in plan.assignments:
        action = actions.get(assignment.action_id)
        if action is None:
            violations.append(f"UNKNOWN_ACTION:{assignment.action_id}")
            continue
        start, finish = assignment.start_minute, assignment.finish_minute
        if type(start) is not int or type(finish) is not int:
            violations.append(f"INVALID_TIME:{action.id}")
            continue
        if finish - start != action.duration_minutes:
            violations.append(f"INVALID_DURATION:{action.id}")
        if start < 0 or start >= finish or finish > problem.horizon_minutes:
            violations.append(f"HORIZON:{action.id}")
        if start % problem.step_minutes:
            violations.append(f"START_GRID:{action.id}")
        if start < action.opens_minute or finish > action.closes_minute:
            violations.append(f"ACCESS_WINDOW:{action.id}")
        if any(required not in finishes or finishes[required] > start for required in action.prerequisites):
            violations.append(f"PREREQUISITE:{action.id}")
        unique_crews = set(assignment.crew_ids)
        if len(unique_crews) != action.crew_count or len(unique_crews) != len(assignment.crew_ids):
            violations.append(f"CREW_COUNT:{action.id}")
        for crew_id in sorted(unique_crews):
            crew = crews.get(crew_id)
            if crew is None:
                violations.append(f"UNKNOWN_CREW:{crew_id}")
                continue
            if action.required_skill not in crew.skills:
                violations.append(f"CREW_SKILL:{crew_id}:{action.id}")
            if start < crew.available_from or finish > crew.available_until:
                violations.append(f"CREW_AVAILABILITY:{crew_id}:{action.id}")
            booked[crew_id].append((start, finish))
        spent += action.cost
        for material, amount in action.materials:
            materials[material] = materials.get(material, 0) + amount

    if spent > problem.budget:
        violations.append("BUDGET")
    inventory = dict(problem.inventory)
    for material, amount in sorted(materials.items()):
        if amount > inventory.get(material, 0):
            violations.append(f"MATERIALS:{material}")
    for crew_id, intervals in booked.items():
        intervals.sort()
        if any(left[1] > right[0] for left, right in pairwise(intervals)):
            violations.append(f"CREW_OVERLAP:{crew_id}")
    return Validation(not violations, tuple(sorted(set(violations))))


def repair_windows(problem: PlanningProblem, plan: Plan) -> tuple[RepairWindowData, ...]:
    """Convert crew bookings to simulator windows; the travel interval precedes repair."""
    actions = {action.id: action for action in problem.actions}
    return tuple(
        RepairWindowData(
            actions[assignment.action_id].asset_id,
            assignment.start_minute + actions[assignment.action_id].travel_minutes,
            assignment.finish_minute,
        )
        for assignment in plan.assignments
    )


def _check_outcome(outcome: ServiceOutcome) -> ServiceOutcome:
    if (
        not isfinite(outcome.weighted_downtime)
        or outcome.weighted_downtime < 0
        or outcome.restored_count < 0
        or outcome.offline_count < 0
    ):
        raise ValueError("Scorer returned an invalid service outcome")
    return outcome


def _cost(problem: PlanningProblem, plan: Plan) -> int:
    scheduled = {assignment.action_id for assignment in plan.assignments}
    return sum(action.cost for action in problem.actions if action.id in scheduled)


def _crew_minutes(plan: Plan) -> int:
    return sum(
        (assignment.finish_minute - assignment.start_minute) * len(assignment.crew_ids)
        for assignment in plan.assignments
    )


def _metrics(
    problem: PlanningProblem,
    plan: Plan,
    nominal: ServiceOutcome,
    downside: list[float],
) -> PlanMetrics:
    n_worst = (len(downside) + 9) // 10
    return PlanMetrics(
        weighted_downtime=nominal.weighted_downtime,
        mean_downtime=fmean(downside),
        worst_decile_downtime=fmean(sorted(downside, reverse=True)[:n_worst]),
        restored_count=nominal.restored_count,
        offline_count=nominal.offline_count,
        cost=_cost(problem, plan),
        crew_minutes=_crew_minutes(plan),
    )


def score_plan(
    problem: PlanningProblem,
    plan: Plan,
    scorer: Scorer,
    belief_draws: tuple[int, ...],
) -> PlanMetrics:
    """Score a validated schedule using nominal and common sampled simulator outcomes."""
    validation = validate_plan(problem, plan)
    if not validation.feasible:
        raise ValueError("Infeasible recovery plan: " + ", ".join(validation.violations))
    _check_draws(belief_draws)
    return _score_valid_plan(problem, plan, scorer, belief_draws)


def _score_valid_plan(
    problem: PlanningProblem,
    plan: Plan,
    scorer: Scorer,
    belief_draws: tuple[int, ...],
) -> PlanMetrics:
    nominal = _check_outcome(scorer(plan, None))
    downside = [_check_outcome(scorer(plan, draw)).weighted_downtime for draw in belief_draws]
    return _metrics(problem, plan, nominal, downside)


def _check_draws(draws: tuple[int, ...]) -> None:
    if not draws or len(set(draws)) != len(draws):
        raise ValueError("Provide at least one belief draw and no duplicate draw IDs")


def _ordered_actions(problem: PlanningProblem) -> tuple[RepairAction, ...]:
    by_id = {action.id: action for action in problem.actions}
    ordered = sorted(problem.actions, key=lambda action: (-action.priority, action.id))
    graph = {action.id: tuple(sorted(action.prerequisites)) for action in ordered}
    return tuple(by_id[action_id] for action_id in TopologicalSorter(graph).static_order())


def _options(problem: PlanningProblem, action: RepairAction) -> Iterable[Assignment]:
    crews = sorted(
        (crew for crew in problem.crews if action.required_skill in crew.skills),
        key=lambda crew: crew.id,
    )
    groups = tuple(combinations(crews, action.crew_count))
    duration = action.duration_minutes
    step = problem.step_minutes
    earliest = (action.opens_minute + step - 1) // step * step
    deadline = min(action.closes_minute, problem.horizon_minutes)
    for start in range(earliest, deadline - duration + 1, step):
        finish = start + duration
        for group in groups:
            if all(crew.available_from <= start and finish <= crew.available_until for crew in group):
                yield Assignment(action.id, tuple(crew.id for crew in group), start, finish)


def _signature(plan: Plan) -> tuple[tuple[int, str, tuple[str, ...]], ...]:
    return tuple(
        (assignment.start_minute, assignment.action_id, assignment.crew_ids)
        for assignment in plan.assignments
    )


def _extend(plan: Plan, assignment: Assignment) -> Plan:
    return Plan(
        tuple(
            sorted(
                (*plan.assignments, assignment),
                key=lambda item: (item.start_minute, item.action_id, item.crew_ids),
            )
        )
    )


def _next_actions(
    problem: PlanningProblem,
    actions: tuple[RepairAction, ...],
    options: dict[str, tuple[Assignment, ...]],
    plan: Plan,
) -> Iterator[Plan]:
    booked = {assignment.action_id for assignment in plan.assignments}
    for action in actions:
        if action.id in booked or not booked.issuperset(action.prerequisites):
            continue
        for assignment in options[action.id]:
            trial = _extend(plan, assignment)
            if validate_plan(problem, trial).feasible:
                yield trial
                break


def _greedy(
    problem: PlanningProblem,
    actions: tuple[RepairAction, ...],
    options: dict[str, tuple[Assignment, ...]],
) -> Plan:
    plan = Plan()
    while True:
        proposed = next(_next_actions(problem, actions, options, plan), None)
        if proposed is None:
            return plan
        plan = proposed


def _enumerate(
    problem: PlanningProblem,
    actions: tuple[RepairAction, ...],
    options: dict[str, tuple[Assignment, ...]],
    limit: int,
) -> tuple[list[Plan], int, bool]:
    schedules = []
    examined = 0
    truncated = False

    def visit(index: int, plan: Plan) -> None:
        nonlocal examined, truncated
        if examined == limit:
            truncated = True
            return
        examined += 1
        if index == len(actions):
            if plan.assignments:
                schedules.append(plan)
            return
        for assignment in options[actions[index].id]:
            trial = _extend(plan, assignment)
            if validate_plan(problem, trial).feasible:
                visit(index + 1, trial)
                if truncated:
                    return
        visit(index + 1, plan)

    visit(0, Plan())
    return schedules, examined, truncated


def _single_agent(
    problem: PlanningProblem,
    actions: tuple[RepairAction, ...],
    options: dict[str, tuple[Assignment, ...]],
    scorer: Scorer,
    budget: int,
) -> tuple[Plan, int]:
    plan = Plan()
    calls = 0
    best_loss = float("inf")
    while calls < budget:
        ranked = []
        possibilities = islice(_next_actions(problem, actions, options, plan), budget - calls)
        for trial in possibilities:
            loss = _check_outcome(scorer(trial, None)).weighted_downtime
            calls += 1
            if loss < best_loss:
                ranked.append((loss, _cost(problem, trial), _signature(trial), trial))
        if not ranked:
            break
        best_loss, _, _, plan = min(ranked, key=lambda item: item[:3])
    return plan, calls


def _no_plan_reasons(
    problem: PlanningProblem, options: dict[str, tuple[Assignment, ...]]
) -> tuple[str, ...]:
    if not problem.actions:
        return ("NO_ACTIONS_IN_HORIZON",)
    constraints = []
    if not problem.crews:
        constraints.append("NO_CREWS")
    if all(action.cost > problem.budget for action in problem.actions):
        constraints.append("INSUFFICIENT_BUDGET")
    if problem.crews and not any(options.values()):
        constraints.append("NO_COMPATIBLE_CREW_AND_TIME_WINDOW")
    if not constraints:
        constraints.append("NO_SCHEDULE_SATISFIES_CONSTRAINTS")
    return tuple(constraints)


def compare(
    problem: PlanningProblem,
    scorer: Scorer,
    belief_draws: tuple[int, ...],
    *,
    max_search_states: int = 10_000,
    tool_call_budget: int = 16,
    llm_call_budget: int = 0,
) -> tuple[PlanResult, ...]:
    """Compare B1–B4 on the same resources and caller-provided belief simulator.

    B2 and B3 enumerate finite grid schedules. A truncated search is reported
    explicitly and makes no optimality claim. B4 uses a bounded single-role
    deterministic fallback and does not call a model.
    """
    _check_draws(belief_draws)
    if max_search_states < 1 or tool_call_budget < 0 or llm_call_budget < 0:
        raise ValueError("Search limit must be positive and call budgets must be nonnegative")
    started = perf_counter()
    actions = _ordered_actions(problem)
    options = {action.id: tuple(_options(problem, action)) for action in actions}
    preparation_seconds = perf_counter() - started

    def result(
        strategy: str,
        mode: str,
        status: str,
        plan: Plan,
        metrics: PlanMetrics | None,
        seconds: float,
        *,
        reasons: tuple[str, ...] = (),
        states: int | None = None,
        tool_calls: int = 0,
    ) -> PlanResult:
        validation = validate_plan(problem, plan) if plan.assignments else Validation(False, ())
        return PlanResult(
            strategy=strategy,
            status="FEASIBLE" if validation.feasible else "NO_FEASIBLE_PLAN_FOUND",
            solver_status=status if validation.feasible or reasons else "no_feasible_plan",
            plan=plan if validation.feasible else None,
            metrics=metrics if validation.feasible else None,
            reasons=() if validation.feasible else reasons or _no_plan_reasons(problem, options),
            violations=validation.violations,
            planning_ms=round((preparation_seconds + seconds) * 1000, 3),
            execution_mode=mode,
            llm_calls=0,
            llm_tokens=0,
            llm_call_budget=llm_call_budget,
            tool_calls=tool_calls,
            tool_call_budget=tool_call_budget if strategy == "B4" else None,
            states_examined=states,
        )

    started = perf_counter()
    greedy = _greedy(problem, actions, options)
    result_b1 = result(
        "B1", "deterministic_greedy", "heuristic", greedy,
        _score_valid_plan(problem, greedy, scorer, belief_draws) if greedy.assignments else None,
        perf_counter() - started,
    )

    started = perf_counter()
    schedules, examined, truncated = _enumerate(problem, actions, options, max_search_states)
    search_seconds = perf_counter() - started
    search_status = "search_limit" if truncated else "optimal"
    search_reasons = ("SEARCH_LIMIT_REACHED",) if truncated else ()

    started = perf_counter()
    nominal_scores = [(plan, _check_outcome(scorer(plan, None))) for plan in schedules]
    nominal_plan, nominal = min(
        nominal_scores,
        key=lambda item: (item[1].weighted_downtime, _cost(problem, item[0]), _signature(item[0])),
        default=(Plan(), None),
    )
    nominal_metrics = None
    if nominal is not None:
        samples = [_check_outcome(scorer(nominal_plan, draw)).weighted_downtime for draw in belief_draws]
        nominal_metrics = _metrics(problem, nominal_plan, nominal, samples)
    result_b2 = result(
        "B2", "deterministic_nominal", search_status, nominal_plan, nominal_metrics,
        search_seconds + perf_counter() - started, reasons=search_reasons, states=examined,
    )

    started = perf_counter()
    robust_scores = ((plan, _score_valid_plan(problem, plan, scorer, belief_draws)) for plan in schedules)
    robust_plan, robust_metrics = min(
        robust_scores,
        key=lambda item: (
            item[1].worst_decile_downtime,
            item[1].mean_downtime,
            item[1].weighted_downtime,
            item[1].cost,
            _signature(item[0]),
        ),
        default=(Plan(), None),
    )
    result_b3 = result(
        "B3", "deterministic_robust", search_status, robust_plan, robust_metrics,
        search_seconds + perf_counter() - started, reasons=search_reasons, states=examined,
    )

    started = perf_counter()
    single, calls = _single_agent(problem, actions, options, scorer, tool_call_budget)
    result_b4 = result(
        "B4", "deterministic_single_agent_fallback", "fallback", single,
        _score_valid_plan(problem, single, scorer, belief_draws) if single.assignments else None,
        perf_counter() - started, tool_calls=calls,
        reasons=("TOOL_CALL_BUDGET_EXHAUSTED",) if not tool_call_budget else (),
    )
    return result_b1, result_b2, result_b3, result_b4
