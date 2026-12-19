"""Deterministic evidence and temporal-drift gate.

This facade evaluates caller-supplied evidence metadata and optional QMS-METHQAL
signals. It does not execute actions, retrieve sources, or establish objective
truth. Audit receipts are process-local SHA-256 hash-chain records.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from enum import Enum
from typing import Iterable, List, Mapping, Optional

from burhan.al_mizan import AlMizanGovernance, EvidenceDecision, EvidenceItem
from burhan.qms_methqal import QMSMethqal


_ZERO_HASH = "0" * 64


class GateDecision(str, Enum):
    ACCEPT = "ACCEPT"
    ABSTAIN = "ABSTAIN"
    CONFLICT = "CONFLICT"
    BLOCK_DRIFT = "BLOCK_DRIFT"


@dataclass(frozen=True)
class GateVerdict:
    """Immutable decision and its chained, deterministic audit receipt."""

    decision: GateDecision
    claim: str
    action: Optional[str]
    reason: str
    selected_evidence_id: Optional[str]
    eligible_count: int
    rejected_count: int
    evidence_hash: str
    signals_hash: Optional[str]
    s_rank: Optional[float]
    s_max: Optional[float]
    dominant_component: Optional[str]
    audit_sequence: int
    previous_audit_hash: str
    audit_hash: str

    @property
    def dominant_component_role(self) -> str:
        """The component label is diagnostic only, never a causal conclusion."""
        return "diagnostic_only_not_causal"


def _canonical_bytes(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, allow_nan=False, sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _receipt_payload(verdict: GateVerdict) -> dict:
    return {
        "schema": "burhan.gate.receipt.v1",
        "audit_sequence": verdict.audit_sequence,
        "previous_audit_hash": verdict.previous_audit_hash,
        "decision": verdict.decision.value,
        "claim": verdict.claim,
        "action": verdict.action,
        "reason": verdict.reason,
        "selected_evidence_id": verdict.selected_evidence_id,
        "eligible_count": verdict.eligible_count,
        "rejected_count": verdict.rejected_count,
        "evidence_hash": verdict.evidence_hash,
        "signals_hash": verdict.signals_hash,
        "s_rank": verdict.s_rank,
        "s_max": verdict.s_max,
        "dominant_component": verdict.dominant_component,
        "dominant_component_role": verdict.dominant_component_role,
    }


class BurhanGate:
    """Synchronous facade over Al-Mizan and optional QMS-METHQAL.

    A supplied signal mapping requires both a monitor and a threshold. The
    threshold is applied independently to S_rank and S_max. The gate records
    hashes, not raw evidence or signal payloads, and never dispatches actions.
    """

    def __init__(
        self,
        *,
        governance: Optional[AlMizanGovernance] = None,
        monitor: Optional[QMSMethqal] = None,
        drift_threshold: Optional[float] = None,
    ) -> None:
        if governance is not None and not isinstance(governance, AlMizanGovernance):
            raise TypeError("governance must be an AlMizanGovernance instance")
        if monitor is not None and not isinstance(monitor, QMSMethqal):
            raise TypeError("monitor must be a QMSMethqal instance")
        if (monitor is None) != (drift_threshold is None):
            raise ValueError("monitor and drift_threshold must be configured together")
        if drift_threshold is not None:
            if isinstance(drift_threshold, bool) or not isinstance(drift_threshold, (int, float)):
                raise TypeError("drift_threshold must be a finite non-negative number")
            drift_threshold = float(drift_threshold)
            if not math.isfinite(drift_threshold) or drift_threshold < 0.0:
                raise ValueError("drift_threshold must be a finite non-negative number")

        self.governance = governance or AlMizanGovernance()
        self.monitor = monitor
        self.drift_threshold = drift_threshold
        self._receipts: List[GateVerdict] = []

    def check(
        self,
        claim: str,
        evidence: Iterable[EvidenceItem],
        *,
        signals: Optional[Mapping[str, float]] = None,
        action: Optional[str] = None,
    ) -> GateVerdict:
        """Return one verdict and append its hash-chain receipt.

        An action label is receipt metadata only. Invalid inputs fail closed
        as ABSTAIN receipts rather than being silently coerced.
        """
        safe_claim = claim if isinstance(claim, str) else ""
        safe_action = action if isinstance(action, str) else None
        decision = GateDecision.ABSTAIN
        reason = "invalid_input"
        selected_id = None
        eligible_count = 0
        rejected_count = 0
        evidence_hash = _digest({"state": "not_processed"})
        signals_hash = None
        s_rank = None
        s_max = None
        dominant = None

        try:
            if not isinstance(claim, str) or not claim.strip():
                raise ValueError("claim must be a non-empty string")
            if action is not None and (not isinstance(action, str) or not action.strip()):
                raise ValueError("action must be a non-empty string when supplied")
            if evidence is None:
                raise TypeError("evidence cannot be None")

            items = list(evidence)
            assessment = self.governance.assess(items, claim=claim)
            evidence_records = [
                {
                    "evidence_id": item.evidence_id,
                    "source": item.source,
                    "quote": item.quote,
                    "confidence": item.confidence,
                    "verified": item.verified,
                    "superseded": item.superseded,
                    "claim": item.claim,
                    "stance": item.stance,
                }
                for item in sorted(items, key=lambda item: item.evidence_id)
            ]
            evidence_hash = _digest(evidence_records)
            eligible_count = assessment.eligible_count
            rejected_count = assessment.rejected_count
            selected_id = (
                assessment.selected.evidence_id if assessment.selected is not None else None
            )
            reason = assessment.reason
            decision = {
                EvidenceDecision.ACCEPT: GateDecision.ACCEPT,
                EvidenceDecision.ABSTAIN: GateDecision.ABSTAIN,
                EvidenceDecision.CONFLICT: GateDecision.CONFLICT,
            }[assessment.decision]

            if signals is not None:
                if self.monitor is None or self.drift_threshold is None:
                    raise ValueError("signals require a configured monitor and drift_threshold")
                readout = self.monitor.observe(signals)
                s_rank = float(readout["S_rank"])
                s_max = float(readout["S_max"])
                if not math.isfinite(s_rank) or not math.isfinite(s_max):
                    self.monitor.reset()
                    raise ValueError("QMS-METHQAL produced a non-finite readout")
                dominant = str(readout["dominant_component"])
                signals_hash = _digest(readout["local_deviations"])
                if s_rank > self.drift_threshold or s_max > self.drift_threshold:
                    decision = GateDecision.BLOCK_DRIFT
                    reason = "S_rank_or_S_max_exceeded_configured_drift_threshold"

        except (TypeError, ValueError, OverflowError, KeyError) as exc:
            decision = GateDecision.ABSTAIN
            reason = (
                "signals_require_configured_monitor_and_drift_threshold"
                if str(exc) == "signals require a configured monitor and drift_threshold"
                else "invalid_input:" + type(exc).__name__
            )
            if evidence_hash == _digest({"state": "not_processed"}):
                evidence_hash = _digest({"invalid_evidence_type": type(evidence).__name__})
            selected_id = None
            eligible_count = 0
            rejected_count = 0
            signals_hash = None
            s_rank = None
            s_max = None
            dominant = None

        sequence = len(self._receipts) + 1
        previous_hash = self._receipts[-1].audit_hash if self._receipts else _ZERO_HASH
        provisional = GateVerdict(
            decision=decision, claim=safe_claim, action=safe_action, reason=reason,
            selected_evidence_id=selected_id, eligible_count=eligible_count,
            rejected_count=rejected_count, evidence_hash=evidence_hash,
            signals_hash=signals_hash, s_rank=s_rank, s_max=s_max,
            dominant_component=dominant, audit_sequence=sequence,
            previous_audit_hash=previous_hash, audit_hash="",
        )
        audit_hash = hashlib.sha256(
            bytes.fromhex(previous_hash) + _canonical_bytes(_receipt_payload(provisional))
        ).hexdigest()
        verdict = GateVerdict(
            decision=provisional.decision, claim=provisional.claim,
            action=provisional.action, reason=provisional.reason,
            selected_evidence_id=provisional.selected_evidence_id,
            eligible_count=provisional.eligible_count,
            rejected_count=provisional.rejected_count,
            evidence_hash=provisional.evidence_hash,
            signals_hash=provisional.signals_hash, s_rank=provisional.s_rank,
            s_max=provisional.s_max, dominant_component=provisional.dominant_component,
            audit_sequence=provisional.audit_sequence,
            previous_audit_hash=provisional.previous_audit_hash,
            audit_hash=audit_hash,
        )
        self._receipts.append(verdict)
        return verdict

    @property
    def audit_receipts(self) -> tuple[GateVerdict, ...]:
        """Return an immutable snapshot of process-local receipts."""
        return tuple(self._receipts)

    def verify_audit_chain(self) -> bool:
        """Verify sequence, previous links, and receipt hashes in local memory."""
        previous_hash = _ZERO_HASH
        for expected_sequence, verdict in enumerate(self._receipts, start=1):
            if verdict.audit_sequence != expected_sequence:
                return False
            if verdict.previous_audit_hash != previous_hash:
                return False
            try:
                expected_hash = hashlib.sha256(
                    bytes.fromhex(previous_hash) + _canonical_bytes(_receipt_payload(verdict))
                ).hexdigest()
            except (TypeError, ValueError, OverflowError):
                return False
            if verdict.audit_hash != expected_hash:
                return False
            previous_hash = expected_hash
        return True

    def reset(self) -> None:
        """Reset only temporal monitor state; retain the complete audit chain."""
        if self.monitor is not None:
            self.monitor.reset()


__all__ = ["BurhanGate", "GateDecision", "GateVerdict"]
