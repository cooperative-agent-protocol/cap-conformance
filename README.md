<!--
SPDX-License-Identifier: Apache-2.0
Copyright 2026 CAP Authors
-->

# CAP Conformance Suite (`cap-conformance`)

Protocol conformance and interoperability test suites for the **Cooperative Agent Protocol (CAP)**, spanning Core runtime messaging, Spatial Authority Kernel safety invariants (**RFC-0004**), security RBAC/mTLS, and multi-agent dialogue.

## Package Layout

The canonical Python package is **`cap_conformance`** (`cap_bench` is retained as a backward-compatible alias).

## Conformance Levels

### Level 1: Core Transport & Lifecycle
- `test_handshake.py` — `CapabilityManifest` exchange and field validation
- `test_heartbeat.py` — `Heartbeat` reception and schema validation
- `test_work_order_lifecycle.py` — `WorkOrder` -> `Ack` -> `Progress` -> terminal states
- `test_error_handling.py` — Invalid state transitions, stream survival, UUID & `correlation_id` checks
- `test_concurrent_work_orders.py`, `test_reconnection.py`, `test_timeout_cascade.py`

### Level 2: Spatial Authority Kernel (RFC-0004) & Coordination
- `test_rfc0004_authority_conformance.py` — **CAP v2 Spatial Authority Conformance**:
  - Protobuf wire round-trip (`AuthorityFrame`, fingerprint verification, foreign-site rejection)
  - Tighten-before-loosen mutual exclusion (`SafeS1`), per-cell counted attestations, out-of-order grant fencing
  - Post-freeze `UnbindOnWitness` timing rules (`since >= end + brake + eps`)
  - Journal-loss `Restart -> waitTime -> waitRegister -> Reopen` epoch recovery
  - Shape-Pose Sieve absence certification & `AuthorityRefusal` active-witness viewpoint conformance
- `test_reservation.py`, `test_handover.py`, `test_mode_command.py`, `test_mqtt_transport.py`

### Level 3: Intelligence & Security
- `test_entity_descriptor_lifecycle.py`, `test_dialogue.py`, `test_dialogue_edge_cases.py`
- `test_security.py` — ECDSA P-256 certificate generation & Role x Message RBAC matrix
- `test_interop_ts.py` — Python <-> TypeScript wire interoperability (auto-skipped if Node modules are absent)

## Running the Suite

```bash
PYTHONPATH=../cap-spec/gen/python:../cap-reference/python:. \
  pytest tests/ -q
```

## License

Apache License 2.0
