# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 CAP Authors
"""CAP Conformance (`cap_conformance`) — YAML-driven E2E scenario evaluation for CAP.

Defines the scenario, metric, and failure-label vocabulary used by the
conformance suite. The metric keys here are intended to be reused by
downstream concepts (e.g. ``SkillManifest.expected_effects`` and
``Episode.total_outcome.kpis``) so a single label flows end-to-end.
"""

from cap_conformance.schema import (
    ExpectedAssignmentSpec,
    ExpectedTaskGraph,
    InitialWorld,
    MachineSpec,
    ObstacleSpec,
    ScenarioResult,
    ScenarioSpec,
    SimulatorOverrides,
    SuccessMetrics,
    ZoneSpec,
    load_scenario,
)
from cap_conformance.taxonomy import FailureLabel, RecoveryAction

__all__ = [
    "ExpectedAssignmentSpec",
    "ExpectedTaskGraph",
    "FailureLabel",
    "InitialWorld",
    "MachineSpec",
    "ObstacleSpec",
    "RecoveryAction",
    "ScenarioResult",
    "ScenarioSpec",
    "SimulatorOverrides",
    "SuccessMetrics",
    "ZoneSpec",
    "load_scenario",
]
