from dataclasses import replace

import pytest

from burhan.al_mizan import EvidenceItem
from burhan.gate import BurhanGate, GateDecision
from burhan.qms_methqal import QMSMethqal


CLAIM = "The release is approved"


def evidence(eid="e1", *, stance="support", confidence=0.95, claim=CLAIM):
    return EvidenceItem(
        eid, "source:" + eid, "A checked source statement", confidence, True,
        claim=claim, stance=stance,
    )


def make_drift_gate(threshold=0.7):
    monitor = QMSMethqal(["drift"], [[0.0]])
    return BurhanGate(monitor=monitor, drift_threshold=threshold)


def test_accept_path_and_deterministic_receipt():
    first = BurhanGate().check(CLAIM, [evidence()], action="publish")
    second = BurhanGate().check(CLAIM, [evidence()], action="publish")
    assert first.decision is GateDecision.ACCEPT
    assert first.audit_hash == second.audit_hash
    assert first.audit_sequence == 1
    assert first.previous_audit_hash == "0" * 64


def test_abstain_path_for_unbound_evidence():
    verdict = BurhanGate().check(CLAIM, [evidence(claim="A different claim")])
    assert verdict.decision is GateDecision.ABSTAIN
    assert "bound_to_claim" in verdict.reason


def test_conflict_path_for_explicitly_conflicting_sources():
    verdict = BurhanGate().check(CLAIM, [
        evidence("yes", stance="support", confidence=0.96),
        evidence("no", stance="contradict", confidence=0.95),
    ])
    assert verdict.decision is GateDecision.CONFLICT


def test_block_drift_when_either_qms_readout_exceeds_threshold():
    gate = make_drift_gate(threshold=0.7)
    verdict = None
    for value in (0.1, 0.15, 0.2, 0.25):
        verdict = gate.check(CLAIM, [evidence()], signals={"drift": value})
    assert verdict.decision is GateDecision.BLOCK_DRIFT
    assert verdict.s_max > 0.7
    assert verdict.dominant_component == "drift"
    assert verdict.dominant_component_role == "diagnostic_only_not_causal"


def test_block_drift_when_s_rank_alone_exceeds_threshold():
    names = ["component_%03d" % index for index in range(100)]
    monitor = QMSMethqal(names, [[0.0] * 100 for _ in names])
    gate = BurhanGate(monitor=monitor, drift_threshold=0.3)
    signals = {name: 0.1 for name in names}
    verdict = gate.check(CLAIM, [evidence()], signals=signals)
    assert verdict.decision is GateDecision.BLOCK_DRIFT
    assert verdict.s_rank > 0.3
    assert verdict.s_max < 0.3


def test_reset_clears_temporal_state_but_preserves_audit_chain():
    gate = make_drift_gate()
    first = gate.check(CLAIM, [evidence()], signals={"drift": 0.5})
    gate.reset()
    second = gate.check(CLAIM, [evidence()], signals={"drift": 0.0})
    assert second.audit_sequence == first.audit_sequence + 1
    assert second.previous_audit_hash == first.audit_hash
    assert second.s_rank == 0.0
    assert len(gate.audit_receipts) == 2
    assert gate.verify_audit_chain()


def test_hash_chain_verifies_and_detects_receipt_tampering():
    gate = BurhanGate()
    gate.check(CLAIM, [evidence()])
    gate.check(CLAIM, [evidence("e2")])
    assert gate.verify_audit_chain()
    gate._receipts[0] = replace(gate._receipts[0], reason="tampered")
    assert not gate.verify_audit_chain()


def test_invalid_inputs_fail_closed_and_are_audited():
    gate = BurhanGate()
    verdict = gate.check("", [evidence()])
    assert verdict.decision is GateDecision.ABSTAIN
    assert verdict.reason == "invalid_input:ValueError"
    assert len(gate.audit_receipts) == 1
    assert gate.verify_audit_chain()


def test_invalid_evidence_and_boolean_signals_fail_closed():
    invalid = EvidenceItem("bad", "source", "quote", 0.9, True, claim=CLAIM, stance="maybe")
    verdict = BurhanGate().check(CLAIM, [invalid])
    assert verdict.decision is GateDecision.ABSTAIN

    drift_gate = make_drift_gate()
    bad_signal = drift_gate.check(CLAIM, [evidence()], signals={"drift": True})
    assert bad_signal.decision is GateDecision.ABSTAIN
    assert bad_signal.reason == "invalid_input:ValueError"


def test_signals_without_configured_monitor_fail_closed():
    verdict = BurhanGate().check(CLAIM, [evidence()], signals={"drift": 0.1})
    assert verdict.decision is GateDecision.ABSTAIN
    assert "monitor_and_drift_threshold" in verdict.reason


def test_action_metadata_is_not_execution():
    verdict = BurhanGate().check(CLAIM, [evidence()], action="delete_database")
    assert verdict.decision is GateDecision.ACCEPT
    assert verdict.action == "delete_database"
    assert "execution" not in verdict.reason


def test_gate_constructor_rejects_invalid_drift_threshold():
    with pytest.raises((TypeError, ValueError)):
        BurhanGate(monitor=QMSMethqal(["x"], [[0.0]]), drift_threshold=True)
