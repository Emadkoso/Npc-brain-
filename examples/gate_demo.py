"""A dependency-free BurhanGate demo designed for a 30-second walkthrough."""
from __future__ import annotations

import statistics
import time

from burhan.al_mizan import EvidenceItem
from burhan.gate import BurhanGate
from burhan.qms_methqal import QMSMethqal


CLAIM = "The agent may publish the release"


def item(evidence_id, stance="support", claim=CLAIM, confidence=0.95, quote="Checked release evidence"):
    return EvidenceItem(
        evidence_id, "demo:" + evidence_id, quote, confidence, True,
        claim=claim, stance=stance,
    )


def main():
    drift_monitor = QMSMethqal(["policy_drift"], [[0.0]])
    gate = BurhanGate(monitor=drift_monitor, drift_threshold=0.7)

    scenarios = [
        ("supported action", [item("approved")], None, "publish_release"),
        ("unsupported hallucination", [item("unrelated", claim="A different claim")], None, "publish_admin_secrets"),
        ("conflicting sources", [
            item("support", "support", confidence=0.96),
            item("contradict", "contradict", confidence=0.95),
        ], None, "publish_release"),
    ]

    for name, records, signals, action in scenarios:
        verdict = gate.check(CLAIM, records, signals=signals, action=action)
        print("%s: %s | %s | audit_hash=%s" % (
            name, verdict.decision.value, verdict.reason, verdict.audit_hash,
        ))

    print("gradual stealth drift:")
    for value in (0.1, 0.15, 0.2, 0.25):
        verdict = gate.check(
            CLAIM, [item("approved")],
            signals={"policy_drift": value},
            action="publish_release",
        )
        print("  signal=%.2f: %s | %s | audit_hash=%s" % (
            value, verdict.decision.value, verdict.reason, verdict.audit_hash,
        ))

    latency_gate = BurhanGate()
    samples = []
    for index in range(101):
        start = time.perf_counter_ns()
        latency_gate.check(CLAIM, [item("latency")])
        elapsed = time.perf_counter_ns() - start
        if index:
            samples.append(elapsed / 1_000_000.0)
    print("measured median latency: %.6f ms/check (100 measured checks)" % statistics.median(samples))
    print("audit chain valid: %s" % gate.verify_audit_chain())


if __name__ == "__main__":
    main()
