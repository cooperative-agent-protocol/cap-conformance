# Copyright 2026 CAP Authors
# SPDX-License-Identifier: Apache-2.0

"""ADR-013 conformance tests for domain-agnostic MachineSpec extensions and v0 wire compatibility."""

from __future__ import annotations

from cap.v0.core import common_pb2, machine_spec_pb2
from cap.v0.domains.construction import equipment_pb2


def test_machine_spec_packs_construction_work_envelope_in_domain_equipment_any() -> None:
    """ADR-013: Construction-specific geometry packs cleanly into MachineSpec.domain_equipment (google.protobuf.Any)
    while generic attachment_parameters and runtime_namespace stay domain-neutral in cap.v0.core."""
    env = equipment_pb2.ConstructionWorkEnvelope(
        excavator=equipment_pb2.ExcavatorWorkEnvelope(
            subtype=equipment_pb2.EXCAVATOR_SUBTYPE_CRAWLER,
            boom_length_m=5.68,
            arm_length_m=2.92,
            bucket_link_length_m=1.45,
            bucket_capacity_m3=0.80,
            max_reach_m=9.92,
            swing_radius_m=2.75,
        ),
        timings=equipment_pb2.EarthmovingCycleTimings(
            dig_duration_sec=3.2,
            swing_duration_sec=2.1,
            loading_duration_sec=1.0,
            dump_duration_sec=1.8,
        ),
    )

    spec = machine_spec_pb2.MachineSpec(
        model_number="EX-200",
        machine_type=common_pb2.MACHINE_TYPE_EXCAVATOR,
        runtime_namespace="ex200_01",
    )
    spec.domain_equipment.Pack(env)
    spec.attachment_parameters["max_reach_m"] = 9.92
    spec.attachment_parameters["tool_capacity_m3"] = 0.80

    wire = spec.SerializeToString()
    decoded = machine_spec_pb2.MachineSpec.FromString(wire)

    assert decoded.runtime_namespace == "ex200_01"
    assert decoded.attachment_parameters["max_reach_m"] == 9.92
    assert decoded.domain_equipment.Is(equipment_pb2.ConstructionWorkEnvelope.DESCRIPTOR)

    unpacked = equipment_pb2.ConstructionWorkEnvelope()
    assert decoded.domain_equipment.Unpack(unpacked) is True
    assert unpacked.excavator.boom_length_m == 5.68
    assert unpacked.excavator.bucket_capacity_m3 == 0.80
    assert unpacked.timings.dig_duration_sec == 3.2


def test_machine_spec_non_construction_domain_requires_zero_earthmoving_fields() -> None:
    """A warehouse AMR or agricultural rover populates MachineSpec without touching construction fields."""
    amr = machine_spec_pb2.MachineSpec(
        model_number="AMR-PALLET-1500",
        machine_type=common_pb2.MACHINE_TYPE_UNSPECIFIED,
        runtime_namespace="amr_bay_04",
        mobility=machine_spec_pb2.MobilityLimits(
            max_linear_vel_mps=2.2,
            max_angular_vel_radps=1.5,
            arrival_threshold_m=0.05,
        ),
    )
    amr.attachment_parameters["lift_deck_max_kg"] = 1500.0
    amr.attachment_parameters["lift_stroke_m"] = 0.18

    roundtrip = machine_spec_pb2.MachineSpec.FromString(amr.SerializeToString())
    assert roundtrip.runtime_namespace == "amr_bay_04"
    assert roundtrip.attachment_parameters["lift_deck_max_kg"] == 1500.0
    assert not roundtrip.HasField("domain_equipment")
