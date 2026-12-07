# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 CAP Authors
"""Conformance tests for SkillInvocation (RFC-0001, Core).

CAP-Core's SkillInvocation is a domain-agnostic action envelope that carries
domain-specific parameters via google.protobuf.Any. Core conformance requirements:
  - Any Domain Pack's typed params round-trip through Any (preserving type_url and payload)
  - Core can transport payloads without importing or interpreting domain types (identifiable via type_url string alone)
  - metadata (map<string,string>) is free-form and kept separate from strongly typed typed_params

This allows new Domain Packs (Agriculture / Mining / Intralogistics / ...) to plug their
own typed param messages into SkillInvocation.typed_params without modifying CAP-Core.
"""

from __future__ import annotations

from cap.v0.core import intent_pb2 as core_intent_pb2
from cap.v0.core import skill_pb2

# Use Construction Domain Pack typed params as an example domain payload
# (Core itself does not need to know these types — verified by the domain-agnostic test below).
from cap.v0.domains.construction import intent_pb2 as construction_intents
from cap.v0.domains.construction import skills_pb2 as construction


def test_skill_invocation_round_trips_domain_typed_params_via_any():
    """Domain typed params round-trip on the wire via SkillInvocation.typed_params (Any)."""
    params = construction.ExcavateBatchParams(
        target_zone_id="dig-A", target_volume_m3=9.0, max_cycles=3)
    inv = skill_pb2.SkillInvocation(
        skill_id="construction.excavate_batch", skill_name="excavate")
    inv.typed_params.Pack(params)

    inv2 = skill_pb2.SkillInvocation.FromString(inv.SerializeToString())

    assert inv2.skill_id == "construction.excavate_batch"
    assert inv2.typed_params.Is(construction.ExcavateBatchParams.DESCRIPTOR)
    out = construction.ExcavateBatchParams()
    inv2.typed_params.Unpack(out)
    assert out.target_zone_id == "dig-A"
    assert out.target_volume_m3 == 9.0
    assert out.max_cycles == 3


def test_skill_invocation_core_is_domain_agnostic():
    """A Core receiver can read skill_id and type_url without knowing (or unpacking) the domain type.

    CAP-Core requires no changes when adding new domains; type_url identifies which domain and message type is carried.
    """
    params = construction.HaulRouteParams(
        source_zone_id="dig-A", dump_zone_id="dump-A", total_volume_m3=9.0)
    inv = skill_pb2.SkillInvocation(skill_id="construction.haul_route")
    inv.typed_params.Pack(params)

    inv2 = skill_pb2.SkillInvocation.FromString(inv.SerializeToString())
    # Identify without importing/unpacking the domain type (via type_url string alone)
    assert inv2.typed_params.type_url.endswith(
        "cap.v0.domains.construction.HaulRouteParams")
    assert inv2.skill_id == "construction.haul_route"


def test_workorder_carries_typed_invocation_and_parameters_is_deprecated():
    """WorkOrder.invocation (SkillInvocation) carries domain typed params while parameters is deprecated."""
    from cap.v0.core import site_agent_pb2

    wo = site_agent_pb2.WorkOrder(task_id="t1", target_machine_id="zx200", skill="excavate_batch")
    wo.invocation.skill_id = "construction.excavate_batch"
    wo.invocation.typed_params.Pack(
        construction.ExcavateBatchParams(target_zone_id="dig-A", target_volume_m3=9.0, max_cycles=3))

    wo2 = site_agent_pb2.WorkOrder.FromString(wo.SerializeToString())
    assert wo2.invocation.skill_id == "construction.excavate_batch"
    out = construction.ExcavateBatchParams()
    wo2.invocation.typed_params.Unpack(out)
    assert out.target_volume_m3 == 9.0 and out.max_cycles == 3
    # parameters is deprecated in RFC-0001 (typed parameters move to invocation.typed_params)
    fields = {f.name: f for f in site_agent_pb2.WorkOrder.DESCRIPTOR.fields}
    assert fields["parameters"].GetOptions().deprecated is True


def test_skill_execution_carries_typed_invocation_and_parameters_is_deprecated():
    """SkillExecution also carries a typed invocation while legacy string parameters is deprecated."""
    execution = skill_pb2.SkillExecution(
        execution_id="exec-1",
        skill_id="construction.dump",
        machine_id="mst110cr",
        task_id="t1",
        status=skill_pb2.SKILL_EXECUTION_STATUS_RUNNING,
    )
    execution.invocation.skill_id = "construction.dump"
    execution.invocation.typed_params.Pack(
        construction.DumpParams(dump_zone_id="dump-A", volume_m3=3.0))

    execution2 = skill_pb2.SkillExecution.FromString(execution.SerializeToString())
    assert execution2.invocation.skill_id == "construction.dump"
    out = construction.DumpParams()
    execution2.invocation.typed_params.Unpack(out)
    assert out.dump_zone_id == "dump-A"
    assert out.volume_m3 == 3.0

    fields = {f.name: f for f in skill_pb2.SkillExecution.DESCRIPTOR.fields}
    assert fields["parameters"].GetOptions().deprecated is True


def test_construction_skill_params_round_trip_through_workorder_and_skill_execution():
    """Primary Construction Domain Pack typed params round-trip through both WorkOrder and SkillExecution."""
    from cap.v0.core import site_agent_pb2

    cases = [
        (
            "construction.excavate_batch",
            construction.ExcavateBatchParams(
                target_zone_id="dig-A", target_volume_m3=9.0, max_cycles=3),
            construction.ExcavateBatchParams,
            {"target_zone_id": "dig-A", "target_volume_m3": 9.0, "max_cycles": 3},
        ),
        (
            "construction.haul_route",
            construction.HaulRouteParams(
                source_zone_id="dig-A", dump_zone_id="dump-A", total_volume_m3=9.0),
            construction.HaulRouteParams,
            {"source_zone_id": "dig-A", "dump_zone_id": "dump-A", "total_volume_m3": 9.0},
        ),
        (
            "construction.dump",
            construction.DumpParams(dump_zone_id="dump-A", volume_m3=3.0),
            construction.DumpParams,
            {"dump_zone_id": "dump-A", "volume_m3": 3.0},
        ),
    ]

    for skill_id, payload, message_type, expected in cases:
        wo = site_agent_pb2.WorkOrder(task_id=f"wo-{skill_id}", skill=skill_id)
        wo.invocation.skill_id = skill_id
        wo.invocation.typed_params.Pack(payload)
        wo2 = site_agent_pb2.WorkOrder.FromString(wo.SerializeToString())
        out = message_type()
        assert wo2.invocation.typed_params.Unpack(out), skill_id

        execution = skill_pb2.SkillExecution(
            execution_id=f"exec-{skill_id}",
            skill_id=skill_id,
            task_id=wo.task_id,
            machine_id="machine-1",
        )
        execution.invocation.CopyFrom(wo2.invocation)
        execution2 = skill_pb2.SkillExecution.FromString(execution.SerializeToString())
        out2 = message_type()
        assert execution2.invocation.typed_params.Unpack(out2), skill_id

        for field_name, expected_value in expected.items():
            assert getattr(out2, field_name) == expected_value


def test_intent_domain_intent_round_trips_construction_payload_via_any():
    """Intent.domain_intent (Any) carries domain-specific intents while keeping CAP-Core invariant."""
    payload = construction_intents.DigIntent(
        target_volume_m3=3.0,
        bucket_capacity_m3=1.0,
    )
    intent = core_intent_pb2.Intent(
        correlation_id="corr-1",
        machine_id="zx200",
        task_id="t1",
    )
    intent.domain_intent.Pack(payload)

    intent2 = core_intent_pb2.Intent.FromString(intent.SerializeToString())
    assert intent2.WhichOneof("payload") == "domain_intent"
    assert intent2.domain_intent.type_url.endswith(
        "cap.v0.domains.construction.DigIntent")

    out = construction_intents.DigIntent()
    intent2.domain_intent.Unpack(out)
    assert out.target_volume_m3 == 3.0
    assert out.bucket_capacity_m3 == 1.0


def test_legacy_core_construction_intent_arms_are_deprecated():
    """v0 retains legacy core construction intents for wire compatibility while marking them deprecated in descriptors."""
    legacy_message_names = [
        "DigIntent",
        "SwingIntent",
        "LoadTruckIntent",
        "StabilizeArmIntent",
        "DumpIntent",
        "WaitForLoadIntent",
    ]
    for name in legacy_message_names:
        assert getattr(core_intent_pb2, name).DESCRIPTOR.GetOptions().deprecated is True

    fields = {f.name: f for f in core_intent_pb2.Intent.DESCRIPTOR.fields}
    for name in ["dig", "swing", "load_truck", "stabilize_arm", "dump", "wait_for_load"]:
        assert fields[name].GetOptions().deprecated is True


def test_skill_invocation_metadata_is_freeform_and_separate():
    """metadata is a free-form map<string,string>, distinct from strongly typed typed_params."""
    inv = skill_pb2.SkillInvocation(skill_id="construction.dump")
    inv.typed_params.Pack(construction.DumpParams(dump_zone_id="dump-A", volume_m3=3.0))
    inv.metadata["operator_note"] = "second cycle"

    inv2 = skill_pb2.SkillInvocation.FromString(inv.SerializeToString())
    assert inv2.metadata["operator_note"] == "second cycle"
    out = construction.DumpParams()
    inv2.typed_params.Unpack(out)
    assert out.volume_m3 == 3.0
