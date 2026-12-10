"""Deterministic discrete-event simulation for a fictional service network."""

import hashlib
import heapq
import itertools
import random
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Severity = Literal["low", "medium", "high"]
BackupProfile = Literal["reference", "short"]
Service = Literal["ENERGY", "WATER", "HEALTH", "COMMUNICATIONS"]
Sector = Service | Literal["TRANSPORT"]
State = Literal["ONLINE", "DEGRADED", "BACKUP", "OFFLINE", "REPAIRING"]
TriggerKind = Literal["OUTAGE", "REPAIR_STARTED", "REPAIR_COMPLETED", "BACKUP_EXPIRED"]

SIMULATION_VERSION = "1.0.0"
_INTERRUPTED = {"OFFLINE", "REPAIRING"}
_PRIORITY = {"REPAIR_COMPLETED": 0, "OUTAGE": 1, "REPAIR_STARTED": 2, "BACKUP_EXPIRED": 3}
_PACK_PATH = Path(__file__).with_name("cairo-synthetic-v1.json")


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class _Evidence(_Frozen):
    data_class: Literal["synthetic"] = "synthetic"
    source: str = Field(min_length=1)


class Position(_Frozen):
    x: int = Field(ge=0, le=100, strict=True)
    y: int = Field(ge=0, le=100, strict=True)


class Asset(_Evidence):
    id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    label_ar: str = Field(min_length=1)
    sector: Sector
    position: Position
    backup_minutes: int = Field(ge=0, strict=True)
    impact_weight: int = Field(ge=0, strict=True)


class Dependency(_Evidence):
    id: str = Field(min_length=1)
    supplier_id: str
    consumer_id: str
    service: Service
    required: bool


class AccessPath(_Evidence):
    id: str = Field(min_length=1)
    from_asset_id: str
    to_asset_id: str
    label: str = Field(min_length=1)
    label_ar: str = Field(min_length=1)


class OutageSchedule(_Frozen):
    asset_id: str
    low: int = Field(ge=0, strict=True)
    medium: int = Field(ge=0, strict=True)
    high: int = Field(ge=0, strict=True)


class ScenarioPack(_Evidence):
    id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    label_ar: str = Field(min_length=1)
    description: str = Field(min_length=1)
    description_ar: str = Field(min_length=1)
    dataset_version: str = Field(min_length=1)
    dataset_sha256: str = ""
    country_code: str = Field(pattern=r"^[A-Z]{2}$")
    region: str = Field(min_length=1)
    region_ar: str = Field(min_length=1)
    assets: tuple[Asset, ...] = Field(min_length=1)
    dependencies: tuple[Dependency, ...]
    access_paths: tuple[AccessPath, ...]
    outages: tuple[OutageSchedule, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_links(self) -> "ScenarioPack":
        assets = {asset.id: asset for asset in self.assets}
        if len(assets) != len(self.assets):
            raise ValueError("asset IDs must be unique")
        edge_ids = [edge.id for edge in (*self.dependencies, *self.access_paths)]
        if len(set(edge_ids)) != len(edge_ids):
            raise ValueError("edge IDs must be unique")
        for edge in self.dependencies:
            supplier = assets.get(edge.supplier_id)
            consumer = assets.get(edge.consumer_id)
            if supplier is None or consumer is None or supplier.sector != edge.service or consumer.sector == "TRANSPORT":
                raise ValueError(f"invalid service dependency {edge.id}")
        for path in self.access_paths:
            origin = assets.get(path.from_asset_id)
            if origin is None or origin.sector != "TRANSPORT" or path.to_asset_id not in assets:
                raise ValueError(f"invalid schematic access path {path.id}")
        outage_ids = {outage.asset_id for outage in self.outages}
        if len(outage_ids) != len(self.outages) or not outage_ids <= assets.keys():
            raise ValueError("outages must reference unique modeled assets")
        topology = TopologicalSorter()
        for edge in self.dependencies:
            topology.add(edge.consumer_id, edge.supplier_id)
        try:
            topology.prepare()
        except CycleError as error:
            raise ValueError("service dependencies must be acyclic for this scenario fixture") from error
        return self


@dataclass(frozen=True)
class DirectOutage:
    asset_id: str
    minute: int


@dataclass(frozen=True)
class RepairWindow:
    asset_id: str
    starts_minute: int
    ends_minute: int


class TimelineEvent(_Frozen):
    id: str
    minute: int
    asset_id: str
    previous_state: State
    state: State
    kind: str
    cause_event_id: str | None
    dependency_id: str | None
    data_class: Literal["synthetic"] = "synthetic"
    backup_minutes: int | None = None


class SimulationResult(_Frozen):
    timeline: tuple[TimelineEvent, ...]
    asset_states: dict[str, State]
    weighted_downtime: int
    offline_count: int
    restored_count: int


@cache
def load_scenario() -> ScenarioPack:
    """Load the validated built-in country pack and identify its exact bytes."""
    data = _PACK_PATH.read_bytes()
    pack = ScenarioPack.model_validate_json(data)
    return pack.model_copy(update={"dataset_sha256": hashlib.sha256(data).hexdigest()})


def direct_outages(pack: ScenarioPack, severity: Severity) -> tuple[DirectOutage, ...]:
    outages = (DirectOutage(item.asset_id, getattr(item, severity)) for item in pack.outages)
    return tuple(sorted(outages, key=lambda item: (item.minute, item.asset_id)))


def _backup_durations(pack: ScenarioPack, seed: int, profile: BackupProfile) -> dict[str, int]:
    generator = random.Random(seed)
    durations = {}
    for asset in sorted(pack.assets, key=lambda item: item.id):
        if asset.backup_minutes == 0:
            durations[asset.id] = 0
            continue
        base = asset.backup_minutes if profile == "reference" else asset.backup_minutes // 2
        durations[asset.id] = max(1, base + generator.choice((-5, 0, 5)))
    return durations


class _Simulation:
    def __init__(self, pack: ScenarioPack, backups: dict[str, int]):
        self.assets = {asset.id: asset for asset in pack.assets}
        self.incoming = {asset.id: [] for asset in pack.assets}
        self.outgoing = {asset.id: [] for asset in pack.assets}
        for dependency in pack.dependencies:
            self.incoming[dependency.consumer_id].append(dependency)
            self.outgoing[dependency.supplier_id].append(dependency)
        self.states: dict[str, State] = dict.fromkeys(self.assets, "ONLINE")
        self.state_since = dict.fromkeys(self.assets, 0)
        self.backups = backups
        self.timeline: list[TimelineEvent] = []
        self.queue: list[tuple[int, int, int, TriggerKind, str, TimelineEvent | None]] = []
        self.sequence = itertools.count()
        self.damage: dict[str, TimelineEvent] = {}
        self.repairs: dict[str, TimelineEvent] = {}
        self.backup_events: dict[str, TimelineEvent] = {}
        self.weighted_loss = 0
        self.restored: set[str] = set()

    def schedule(
        self,
        minute: int,
        kind: TriggerKind,
        asset_id: str,
        backup_event: TimelineEvent | None = None,
    ) -> None:
        heapq.heappush(
            self.queue,
            (minute, _PRIORITY[kind], next(self.sequence), kind, asset_id, backup_event),
        )

    def change(
        self,
        asset_id: str,
        minute: int,
        state: State,
        kind: str,
        *,
        cause: TimelineEvent | None = None,
        dependency_id: str | None = None,
        backup_minutes: int | None = None,
        record_unchanged: bool = False,
    ) -> TimelineEvent | None:
        previous = self.states[asset_id]
        if previous == state and not record_unchanged:
            return None
        if previous == "BACKUP":
            self.backup_events.pop(asset_id, None)
        if previous in _INTERRUPTED:
            self.weighted_loss += self.assets[asset_id].impact_weight * (minute - self.state_since[asset_id])
            if state not in _INTERRUPTED:
                self.restored.add(asset_id)
        event = TimelineEvent(
            id=f"EV-{len(self.timeline) + 1:03d}",
            minute=minute,
            asset_id=asset_id,
            previous_state=previous,
            state=state,
            kind=kind,
            cause_event_id=cause.id if cause is not None else None,
            dependency_id=dependency_id,
            backup_minutes=backup_minutes,
        )
        self.timeline.append(event)
        self.states[asset_id] = state
        self.state_since[asset_id] = minute
        if (previous in _INTERRUPTED) != (state in _INTERRUPTED):
            for edge in self.outgoing[asset_id]:
                self.reconcile(edge.consumer_id, event, edge)
        return event

    def reconcile(
        self,
        asset_id: str,
        cause: TimelineEvent,
        dependency: Dependency,
    ) -> None:
        if asset_id in self.damage or asset_id in self.repairs:
            return
        self.apply_dependencies(asset_id, cause.minute, cause, dependency.id)

    def apply_dependencies(
        self,
        asset_id: str,
        minute: int,
        cause: TimelineEvent,
        dependency_id: str | None,
        completion: bool = False,
    ) -> None:
        missing = [
            edge for edge in self.incoming[asset_id] if self.states[edge.supplier_id] in _INTERRUPTED
        ]
        essential = next((edge for edge in missing if edge.required), None)
        current = self.states[asset_id]
        if essential is not None:
            if current in {"BACKUP", "OFFLINE"}:
                return
            duration = self.backups[asset_id]
            if duration > 0:
                event = self.change(
                    asset_id,
                    minute,
                    "BACKUP",
                    "BACKUP_STARTED",
                    cause=cause,
                    dependency_id=essential.id,
                    backup_minutes=duration,
                )
                if event is not None:
                    self.backup_events[asset_id] = event
                    self.schedule(minute + duration, "BACKUP_EXPIRED", asset_id, event)
            else:
                self.change(asset_id, minute, "OFFLINE", "DEPENDENCY_LOST", cause=cause, dependency_id=essential.id)
            return
        if completion:
            kind = "REPAIR_COMPLETED"
        elif missing:
            kind = "DEPENDENCY_DEGRADED"
        else:
            kind = "SERVICE_RESTORED"
        new_state: State = "DEGRADED" if missing else "ONLINE"
        self.change(asset_id, minute, new_state, kind, cause=cause, dependency_id=dependency_id)

    def run(self, horizon_minutes: int) -> SimulationResult:
        while self.queue and self.queue[0][0] <= horizon_minutes:
            minute, _, _, kind, asset_id, backup_event = heapq.heappop(self.queue)
            if kind == "OUTAGE":
                event = self.change(asset_id, minute, "OFFLINE", "HEAT_STRESS_OUTAGE", record_unchanged=True)
                if event is not None:
                    self.damage[asset_id] = event
            elif kind == "REPAIR_STARTED":
                event = self.change(asset_id, minute, "REPAIRING", kind, cause=self.damage.get(asset_id))
                if event is not None:
                    self.repairs[asset_id] = event
            elif kind == "REPAIR_COMPLETED":
                repair_event = self.repairs.pop(asset_id)
                self.damage.pop(asset_id, None)
                self.apply_dependencies(asset_id, minute, repair_event, None, completion=True)
            elif backup_event is not None and self.backup_events.get(asset_id) == backup_event:
                self.change(
                    asset_id,
                    minute,
                    "OFFLINE",
                    kind,
                    cause=backup_event,
                    dependency_id=backup_event.dependency_id,
                    backup_minutes=backup_event.backup_minutes,
                )
        interrupted = [asset_id for asset_id, state in self.states.items() if state in _INTERRUPTED]
        remaining_loss = sum(
            self.assets[asset_id].impact_weight * (horizon_minutes - self.state_since[asset_id])
            for asset_id in interrupted
        )
        return SimulationResult(
            timeline=tuple(self.timeline),
            asset_states=self.states,
            weighted_downtime=self.weighted_loss + remaining_loss,
            offline_count=len(interrupted),
            restored_count=len(self.restored),
        )


def simulate(
    pack: ScenarioPack,
    *,
    severity: Severity,
    seed: int,
    horizon_minutes: int,
    repairs: Iterable[RepairWindow] = (),
    backup_profile: BackupProfile = "reference",
) -> SimulationResult:
    """Replay initial disruptions and optional scheduled repairs in modeled minutes."""
    if horizon_minutes < 1:
        raise ValueError("horizon must be positive")
    simulation = _Simulation(pack, _backup_durations(pack, seed, backup_profile))
    outages = {outage.asset_id: outage.minute for outage in direct_outages(pack, severity)}
    for asset_id, minute in outages.items():
        simulation.schedule(minute, "OUTAGE", asset_id)
    repair_ids = set()
    for repair in sorted(repairs, key=lambda item: (item.starts_minute, item.asset_id)):
        outage_minute = outages.get(repair.asset_id)
        if (
            outage_minute is None
            or repair.asset_id in repair_ids
            or repair.starts_minute < outage_minute
            or repair.ends_minute <= repair.starts_minute
        ):
            raise ValueError(f"invalid repair window for {repair.asset_id}")
        repair_ids.add(repair.asset_id)
        simulation.schedule(repair.starts_minute, "REPAIR_STARTED", repair.asset_id)
        simulation.schedule(repair.ends_minute, "REPAIR_COMPLETED", repair.asset_id)
    return simulation.run(horizon_minutes)
