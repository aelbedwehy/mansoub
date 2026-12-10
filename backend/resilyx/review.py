"""Read-only recovery review using the planner's evaluated belief scenarios."""

from dataclasses import dataclass
from typing import Literal

from .recovery import PlanResult

Role = Literal["infrastructure", "hazard", "public_impact", "logistics", "finance", "commander"]
Phase = Literal["analysis", "proposal", "validation", "objection", "revision", "selection"]


@dataclass(frozen=True)
class AgentEvent:
    id: str
    role: Role
    phase: Phase
    source: Literal["fallback"]
    summary_ar: str
    summary: str
    evidence_ids: tuple[str, ...]
    strategy_id: str | None


@dataclass(frozen=True)
class ReviewResult:
    winner: PlanResult | None
    events: tuple[AgentEvent, ...]


def review_plans(
    results: tuple[PlanResult, ...],
    *,
    direct_evidence: tuple[str, ...],
    dependency_evidence: tuple[str, ...],
    horizon_minutes: int,
    budget: int,
    crews: int,
) -> ReviewResult:
    """Review pre-validated options. Only belief scores and public evidence enter here."""
    events = []

    def record(role: Role, phase: Phase, ar: str, en: str, evidence: tuple[str, ...], strategy=None):
        events.append(AgentEvent(f"review-{len(events) + 1}", role, phase, "fallback", ar, en, evidence, strategy))

    by_strategy = {result.strategy: result for result in results}
    initial = by_strategy["B1"]
    record("infrastructure", "proposal", "راجعت روابط الخدمات والأعطال المباشرة وبدأت بمقترح الأولوية المحلية.",
           "Reviewed service dependencies and direct outages. Proposed local-priority scheduling for review.",
           (*dependency_evidence, *direct_evidence, "B1"), "B1")
    record("hazard", "analysis", "راجعت تأثير الإجهاد الحراري وتغيّر مدة الاحتياط في محاكاة عدم اليقين.",
           f"Reviewed heat exposure and alternate backup assumptions over {horizon_minutes} minutes.",
           (*direct_evidence, "backup-assumptions"))

    feasible = tuple(result for result in results if result.plan is not None and result.metrics is not None
                     and not result.violations)
    if not feasible:
        record("public_impact", "objection", "الأثر موجود، لكن مفيش جدول إصلاح مؤهل للمقارنة.",
               "Service disruption was observed, and no schedule qualified for comparison.", ("baseline", "B1", "B2"))
        record("logistics", "validation", "قيود الفرق أو الوصول أو الوقت منعت جدولة الإصلاح.",
               "The available windows and crew assignments did not admit a repair schedule.", ("constraints", "B2"))
        record("finance", "validation", f"راجعت حدود الميزانية المتاحة: {budget} وحدة محاكاة.",
               f"Reviewed the limit of {budget} synthetic budget credits.", ("constraints",))
        record("commander", "selection", "مفيش خطة ممكنة ضمن القيود الحالية.",
               "No feasible repair schedule under the supplied constraints.", ("constraints", "B1", "B2", "B3", "B4"))
        return ReviewResult(None, tuple(events))

    def score(result):
        return (result.metrics.worst_decile_downtime, result.metrics.weighted_downtime,
                result.metrics.cost, result.strategy)

    winner = min(feasible, key=score)
    ar = f"الخطة {winner.strategy} حققت أفضل ترتيب حسب أثر الخدمة في أسوأ حالات النموذج."
    en = f"{winner.strategy} had the best ranking on worst-decile service impact across belief draws."
    record("public_impact", "objection" if initial.strategy != winner.strategy else "validation", ar, en,
           ("baseline", "B1", winner.strategy), winner.strategy)
    record("logistics", "validation", f"جدول {winner.strategy} اجتاز فحص الفرق والوصول والوقت.",
           f"{winner.strategy} passed crew, access and time validation with {crews} available teams.",
           ("constraints", winner.strategy), winner.strategy)
    record("finance", "validation", f"تكلفة {winner.strategy} هي {winner.metrics.cost} من {budget} وحدة محاكاة.",
           f"Validated {winner.metrics.cost} of {budget} synthetic budget credits for {winner.strategy}.",
           ("constraints", winner.strategy), winner.strategy)
    if initial.strategy != winner.strategy:
        record("commander", "revision", f"بدّلنا المقترح إلى {winner.strategy} بعد المراجعة.",
               f"Replaced the initial priority proposal with {winner.strategy} after review.",
               ("B1", winner.strategy), winner.strategy)
    record("commander", "selection", f"الخطة المختارة للمراجعة البشرية هي {winner.strategy}.",
           f"Selected {winner.strategy} for human review after independent validation.",
           ("constraints", winner.strategy), winner.strategy)
    return ReviewResult(winner, tuple(events))
