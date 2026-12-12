<!--
SPDX-License-Identifier: Apache-2.0
Copyright 2026 CAP Authors
-->

# CAP Conformance (`cap-conformance`)

> Conformance test suite and scenario evaluation package (`cap_conformance`) for the **Cooperative Agent Protocol (CAP)** — Core (transport / runtime) + Construction Domain Pack v0.

## Package Layout

- `cap_conformance/`: YAML-driven E2E scenario specification schema (`ScenarioSpec`, `load_scenario`), failure taxonomy (`FailureLabel`, `RecoveryAction`), and pluggable scenario evaluation runner (`StubBackend`, `evaluate_outcome`).
- `scenarios/`: Normative earthwork conformance scenarios (`scn_*.yaml`).
- `tests/`: Protocol conformance tests across Core, Coordination, Intelligence, Security, and Cross-Language Interop.
- `benchmarks/`: gRPC heartbeat latency and multi-machine scalability benchmarks.

## Conformance Test Suites

### Level 1: Core

| Test File | Tests | Scope |
|-----------|-------|-------|
| `test_handshake` | 2 | `CapabilityManifest` exchange and field validation |
| `test_heartbeat` | 2 | `Heartbeat` delivery and field validation |
| `test_work_order_lifecycle` | 3 | `WorkOrder` -> `Ack` -> `Progress` -> `Succeeded`/`Failed` |
| `test_error_handling` | 4 | Invalid state transitions, stream survival, UUID validation, `correlation_id` |
| `test_concurrent_work_orders` | 1 | Concurrent `WorkOrder` `DEFERRED`/`REJECTED` handling |
| `test_reconnection` | 1 | `CapabilityManifest` re-transmission on reconnect |
| `test_timeout_cascade` | 2 | Heartbeat timeout detection |
| `test_skill_invocation` | 7 | Domain-agnostic `SkillInvocation` (`google.protobuf.Any`) round-trip (RFC-0001) |
| `test_fleet_member_state` | 3 | Optional `position_sigma_xy_m` and `heading_reference` wire compatibility (RFC-0002) |

### Level 2: Coordination

| Test File | Tests | Scope |
|-----------|-------|-------|
| `test_reservation` | 4 | Reservation grant, release, and conflict arbitration |
| `test_reservation_behavioral` | 3 | Behavioral reservation exclusivity and epoch checks |
| `test_handover` | 4 | `HandoverEvent`, `SafetyEvent`, and `FaultEvent` handling |
| `test_mode_command` | 3 | `ModeCommand` round-trip and `Heartbeat` mode reporting |
| `test_mqtt_transport` | 4 | MQTT connect/disconnect, publish/subscribe, QoS mapping, and deduplication |

### Level 3: Intelligence

| Test File | Tests | Scope |
|-----------|-------|-------|
| `test_entity_descriptor_lifecycle` | 3 | Entity descriptor in manifest, state update, and heartbeat summary |
| `test_entity_descriptor_extended` | 4 | Property updates, interactions, sub-object evolution, and field validation |
| `test_dialogue` | 7 | Dialogue round-trip, provenance, intents, `CROSS_TASK` approval, commits, subgoals, handovers |
| `test_dialogue_edge_cases` | 5 | `TASK` scope approval, `PlanProposal`, and `model_id` validation |

### Security & Property-Based

| Test File | Tests | Scope |
|-----------|-------|-------|
| `test_security` | 14 | RBAC authorization matrix (10) and ECDSA certificate generation (4) |
| `test_property_based` | — | Randomized state-machine transition property tests |

### Cross-Language Interop

| Test File | Tests | Scope |
|-----------|-------|-------|
| `test_interop_ts` | — | Python <-> TypeScript wire interop (requires Node.js + `npm install` in `cap-reference/ts`) |

## Running the Suite

```bash
# Install dependencies
pip install -e ../cap-reference/python
pip install -e .

# Run gRPC and protocol conformance tests (unsatisfied optional external daemons auto-skip)
PYTHONPATH=.:../cap-spec/gen/python:../cap-reference/python \
  pytest tests/ -v

# Run MQTT transport tests (requires Mosquitto on localhost:1883)
pip install aiomqtt
PYTHONPATH=.:../cap-spec/gen/python:../cap-reference/python \
  pytest tests/test_mqtt_transport.py -v

# Run TypeScript interop tests (requires Node.js)
(cd ../cap-reference/ts && npm install)
PYTHONPATH=.:../cap-spec/gen/python:../cap-reference/python \
  pytest tests/test_interop_ts.py -v
```

`test_interop_ts.py` automatically skips when `cap-reference/ts/node_modules` is absent.

## Benchmarks

See [benchmarks/RESULTS.md](benchmarks/RESULTS.md) — 10 concurrent machines, p99 = 1.29 ms.

```bash
PYTHONPATH=.:../cap-spec/gen/python:../cap-reference/python \
  python benchmarks/bench_scalability.py --machines 10 --duration 10
```

## License

Apache License 2.0
