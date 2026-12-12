# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 CAP Authors
"""RFC-0004 Spatial Authority Kernel, Shape-Pose Sieve, and Active Witness conformance tests."""

from __future__ import annotations

import numpy as np
from cap_sdk.authority import codec, kernel, node
from cap_sdk.authority.cells import Grid
from cap_sdk.authority.journal import Journal
from cap_sdk.authority.sieve import Lapsed, Tolerance, VoxelGrid, build_disc_model, certify
from cap_sdk.authority.witness import ObserverCandidate, plan_active_witness

import cap_conformance


def test_cap_conformance_package_exports_vocabulary():
    assert hasattr(cap_conformance, "ScenarioSpec")
    assert hasattr(cap_conformance, "FailureLabel")


def test_rfc0004_wire_codec_roundtrip_and_foreign_config_rejection(tmp_path):
    cfg = kernel.Config(eps=50, brake=800, max_life=3000, register_wait=300)
    setup_a = node.Setup(("excavator-01", "carrier-01"), Grid(0.0, 0.0, 1.0, 20, 20), cfg)
    setup_b = node.Setup(("excavator-01", "carrier-01", "dozer-01"), Grid(0.0, 0.0, 1.0, 20, 20), cfg)

    arb = node.ArbiterNode(setup_a, Journal(tmp_path / "arb.json"))
    gate = node.GateNode(setup_a, "excavator-01", Journal(tmp_path / "gate.json"))

    outs = gate.tick()
    assert outs
    replies = []
    for out in outs:
        wire_frame = codec.encode(setup_a, out)
        assert codec.decode(setup_b, wire_frame, sender="excavator-01") is None
        assert codec.decode(setup_a, wire_frame, sender="unknown-spoof") is None
        decoded = codec.decode(setup_a, wire_frame, sender="excavator-01")
        assert decoded is not None
        replies.extend(arb.on_message(setup_a.index("excavator-01"), decoded.line, decoded.msg))
    assert replies
    reply_wire = codec.encode(setup_a, replies[0])
    assert codec.decode(setup_a, reply_wire) is not None


def test_rfc0004_counted_attestation_fences_reordered_grants_and_preserves_s1():
    cfg = kernel.Config(eps=50, brake=500, max_life=2000, register_wait=200)
    arb = kernel.Arbiter(cfg, (0, 1), range(10), {0: {1}, 1: {8}}, now=0)
    g0, g1 = kernel.Gate(cfg, 0), kernel.Gate(cfg, 1)

    # Initial grant for cell 2 to machine 0 (kept in flight to simulate network reordering)
    stale_grants, _, err = arb.request(0, (2,), 1500, now=100)
    assert err is None and len(stale_grants) == 1

    # Machine 0 attests it is outside cell 2 before stale_grants[0] arrives!
    att_msgs, _ = g0.attest((2,), occ={1})
    assert len(att_msgs) == 1
    arb.on_attest(att_msgs[0])

    # Arbiter can now safely grant cell 2 to incompatible machine 1
    g1_grants, _, err1 = arb.request(1, (2,), 1500, now=150)
    assert err1 is None and len(g1_grants) == 1
    g1.on_grant(g1_grants[0], now=150)
    assert g1.usable(2, now=150) is not None

    # Delayed stale grant finally arrives at g0 -> MUST be rejected by attestation counter!
    g0.on_grant(stale_grants[0], now=160)
    assert g0.usable(2, now=160) is None


def test_rfc0004_post_freeze_witness_unbind_and_journal_loss_epoch_fencing():
    cfg = kernel.Config(eps=50, brake=600, max_life=1500, register_wait=200)
    arb = kernel.Arbiter(cfg, (0, 1), range(10), {0: {3}, 1: {7}}, now=0)
    g0, g1 = kernel.Gate(cfg, 0), kernel.Gate(cfg, 1)

    grants0, _, err = arb.request(0, (3, 4), 1000, now=100)
    assert err is None
    g0.on_grant(grants0[0], now=100)
    # Expiry is 1100; freeze horizon on arbiter clock is 1100 + 600 + 50 = 1750.
    _, claims_early = arb.on_witness(kernel.Witness(kernel.ARB, 0, (4,), since=1749), now=1800)
    assert claims_early == []
    assert arb.request(1, (4,), 1000, now=1800)[2] == "bound to another machine"

    _, claims_ok = arb.on_witness(kernel.Witness(kernel.ARB, 0, (4,), since=1750), now=1800)
    assert ("UnbindOnWitness", (0, 4), False) in claims_ok
    grants1, _, err1 = arb.request(1, (4,), 1000, now=1810)
    assert err1 is None and grants1

    # Journal-loss restart increments epoch and waits max_life + 3*eps = 1650 before registering
    old_epoch = arb.epoch
    arb.restart(now=2000)
    assert arb.epoch == old_epoch + 1 and arb.guard == "waitTime"
    assert arb.request(1, (5,), 1000, now=2500)[2] is not None

    calls, _ = arb.tick(now=2000 + cfg.max_life + 3 * cfg.eps)
    assert arb.guard == "waitRegister" and len(calls) == 2
    for call in calls:
        occ = {3} if call.to == 0 else {4, 7}
        regs, _ = (g0 if call.to == 0 else g1).on_register_call(call, occ)
        arb.on_register(regs[0])
    arb.tick(now=2000 + cfg.max_life + 3 * cfg.eps + 10)
    assert arb.guard == "open"


def test_rfc0004_sieve_soundness_and_refusal_active_witness_conformance():
    auth_grid = Grid(0.0, 0.0, 1.0, 20, 16)
    goal_cells = frozenset(auth_grid.disc(12.0, 8.0, 1.1))
    vg = VoxelGrid.from_authority_roi(auth_grid, goal_cells, margin_m=8.0, subdivide=2)
    model = build_disc_model(
        "peer-01",
        inner_radius=1.1,
        outer_radius=1.8,
        voxel=vg.voxel,
        dim=2,
        tol=Tolerance(tilt=0.02, ground=0.04, margin=0.02),
    )
    lapsed = [Lapsed("peer-01", model, outside=True)]

    # Unobserved ROI: goal cells remain blocked and active witness proposes a viewpoint
    empty_counts = np.zeros(vg.n, dtype=np.int64)
    goal_mask = vg.cells_to_mask(goal_cells)
    obs = ObserverCandidate(
        observer="carrier-01",
        current_pose=(5.0, 8.0, 0.0),
        safe_poses=((5.0, 8.0, 0.0), (6.5, 11.5, -0.5)),
        angular_rays=90,
    )
    refusal, views = plan_active_witness(vg, empty_counts, lapsed, goal_mask, [obs], max_views=1)
    assert len(refusal.blocked_cells) == len(goal_cells)
    assert len(views) == 1 and views[0].expected_goal_cells_released > 0

    # Full clean free-space observation certifies 100% of goal cells
    clear_cert = certify(vg, np.ones(vg.n, dtype=np.int64), lapsed)
    certified_cells = vg.mask_to_cells(~clear_cert.blocked["peer-01"])
    assert goal_cells <= certified_cells
