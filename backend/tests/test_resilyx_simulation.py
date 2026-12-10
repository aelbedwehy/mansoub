from resilyx.simulation import (
    RepairWindow,
    ScenarioPack,
    direct_outages,
    load_scenario,
    simulate,
)


def test_high_stress_trace_matches_hand_calculated_service_losses():
    result = simulate(load_scenario(), severity="high", seed=7, horizon_minutes=120)

    assert [(event.minute, event.asset_id, event.state) for event in result.timeline] == [
        (15, "SYN-ENE-A", "OFFLINE"),
        (15, "SYN-WAT-A", "BACKUP"),
        (25, "SYN-ENE-B", "OFFLINE"),
        (25, "SYN-COM-A", "BACKUP"),
        (40, "SYN-COM-A", "OFFLINE"),
        (40, "SYN-HLT-A", "DEGRADED"),
        (45, "SYN-WAT-A", "OFFLINE"),
        (45, "SYN-HLT-A", "BACKUP"),
        (60, "SYN-HLT-A", "OFFLINE"),
    ]
    assert result.weighted_downtime == 75 * 1800 + 60 * 1400 + 80 * 600
    assert result.offline_count == 5
    assert result.restored_count == 0
    by_id = {event.id: event for event in result.timeline}
    final_health_event = result.timeline[-1]
    health_backup_event = by_id[final_health_event.cause_event_id]
    water_outage_event = by_id[health_backup_event.cause_event_id]
    assert health_backup_event.backup_minutes == 15
    assert water_outage_event.asset_id == "SYN-WAT-A"
    assert health_backup_event.dependency_id == "DEP-WAT-HEALTH"
    assert all(event.data_class == "synthetic" for event in result.timeline)


def test_repair_restores_supply_and_invalidates_pending_backup_event():
    result = simulate(
        load_scenario(),
        severity="high",
        seed=7,
        horizon_minutes=120,
        repairs=[RepairWindow("SYN-ENE-A", 20, 30)],
    )

    assert result.asset_states["SYN-WAT-A"] == "ONLINE"
    assert result.asset_states["SYN-HLT-A"] == "DEGRADED"
    assert not any(event.kind == "BACKUP_EXPIRED" and event.asset_id == "SYN-WAT-A" for event in result.timeline)
    power_events = [event for event in result.timeline if event.asset_id == "SYN-ENE-A"]
    assert [(event.minute, event.state) for event in power_events] == [(15, "OFFLINE"), (20, "REPAIRING"), (30, "ONLINE")]
    assert power_events[-1].cause_event_id == power_events[-2].id
    assert result.restored_count == 1


def test_seed_replays_and_short_backup_cannot_reduce_loss():
    pack = load_scenario()
    reference = simulate(pack, severity="high", seed=7, horizon_minutes=120)
    repeated = simulate(pack, severity="high", seed=7, horizon_minutes=120)
    other_seed = simulate(pack, severity="high", seed=8, horizon_minutes=120)
    short = simulate(pack, severity="high", seed=7, horizon_minutes=120, backup_profile="short")

    assert reference.model_dump_json() == repeated.model_dump_json()
    assert reference.timeline != other_seed.timeline
    assert short.weighted_downtime > reference.weighted_downtime


def test_direct_outage_persists_through_upstream_recovery_when_already_offline():
    data = load_scenario().model_dump(mode="json")
    water = next(asset for asset in data["assets"] if asset["id"] == "SYN-WAT-A")
    water["backup_minutes"] = 0
    data["outages"].append({"asset_id": "SYN-WAT-A", "low": 70, "medium": 50, "high": 20})
    scenario = ScenarioPack.model_validate(data)

    result = simulate(
        scenario,
        severity="high",
        seed=7,
        horizon_minutes=120,
        repairs=[RepairWindow("SYN-ENE-A", 20, 30)],
    )

    assert result.asset_states["SYN-WAT-A"] == "OFFLINE"
    water_events = [event.kind for event in result.timeline if event.asset_id == "SYN-WAT-A"]
    assert water_events == ["DEPENDENCY_LOST", "HEAT_STRESS_OUTAGE"]


def test_engine_uses_alternate_pack_without_region_specific_logic():
    base = load_scenario()
    alternate = ScenarioPack.model_validate_json(
        base.model_dump_json().replace("SYN-", "LAB-").replace(base.id, "second-region-fixture")
    )
    expected = simulate(base, severity="medium", seed=0, horizon_minutes=150)
    other = simulate(alternate, severity="medium", seed=0, horizon_minutes=150)

    assert other.weighted_downtime == expected.weighted_downtime
    assert other.model_dump_json().replace("LAB-", "SYN-") == expected.model_dump_json()
    assert [outage.asset_id for outage in direct_outages(alternate, "medium")] == ["LAB-ENE-A", "LAB-ENE-B"]
    assert all(asset.data_class == "synthetic" and asset.position.x <= 100 for asset in alternate.assets)
    assert all(edge.service != "TRANSPORT" for edge in alternate.dependencies)
