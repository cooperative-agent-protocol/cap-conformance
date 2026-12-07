# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 CAP Authors
"""cap_conformance — canonical Python package for the CAP Conformance Suite.

Provides the scenario, failure-taxonomy, and conformance runner vocabulary
(resolving the legacy ``cap_bench`` package naming collision while maintaining
full backward compatibility for existing ``import cap_bench`` callers).
"""

from cap_bench import (
    ExpectedAssignmentSpec,
    ExpectedTaskGraph,
    FailureLabel,
    InitialWorld,
    MachineSpec,
    ObstacleSpec,
    RecoveryAction,
    ScenarioResult,
    ScenarioSpec,
    SimulatorOverrides,
    SuccessMetrics,
    ZoneSpec,
    load_scenario,
)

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
