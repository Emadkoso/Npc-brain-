"""AL-MIZAN: deterministic evidence and answerability governance.

This module does not discover truth. It evaluates caller-supplied evidence
metadata and returns an auditable accept/abstain/conflict decision.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Optional


class EvidenceDecision(str, Enum):
    ACCEPT = "accept"
    ABSTAIN = "abstain"
    CONFLICT = "conflict"


@dataclass(frozen=True)
class EvidenceItem:
    """A claim-supporting evidence record supplied by a trusted host.

    verified must mean that the host has independently checked the source;
    it must never be set merely because a model asserted it.
    """

    evidence_id: str
    source: str
    quote: str
    confidence: float
    verified: bool
    superseded: bool = False
    claim: str = ""
    stance: str = "unknown"


@dataclass(frozen=True)
class EvidenceAssessment:
    decision: EvidenceDecision
    selected: Optional[EvidenceItem]
    eligible_count: int
    rejected_count: int
    reason: str


class AlMizanGovernance:
    """Fail-closed policy for evidence-backed answerability decisions."""

    def __init__(
        self,
        min_confidence: float = 0.8,
        min_margin: float = 0.1,
        require_verified: bool = True,
    ) -> None:
        self.min_confidence = self._unit_interval(min_confidence, "min_confidence")
        self.min_margin = self._unit_interval(min_margin, "min_margin")
        if not isinstance(require_verified, bool):
            raise TypeError("require_verified must be a bool")
        self.require_verified = require_verified

    @staticmethod
    def _unit_interval(value: float, name: str) -> float:
        if isinstance(value, bool):
            raise ValueError("%s must be a finite number between 0 and 1, not bool" % name)
        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("%s must be a finite number between 0 and 1" % name) from exc
        if not math.isfinite(number) or not 0.0 <= number <= 1.0:
            raise ValueError("%s must be a finite number between 0 and 1" % name)
        return number

    @staticmethod
    def _validate_item(item: EvidenceItem) -> None:
        if not isinstance(item, EvidenceItem):
            raise TypeError("evidence items must be EvidenceItem instances")
        if not isinstance(item.evidence_id, str) or not item.evidence_id.strip():
            raise ValueError("evidence_id must be non-empty")
        if not isinstance(item.source, str) or not item.source.strip():
            raise ValueError("source must be non-empty")
        if not isinstance(item.quote, str) or not item.quote.strip():
            raise ValueError("quote must be non-empty")
        if not isinstance(item.verified, bool) or not isinstance(item.superseded, bool):
            raise TypeError("verified and superseded must be bool values")
        if not isinstance(item.claim, str):
            raise TypeError("claim must be a string")
        if not isinstance(item.stance, str):
            raise TypeError("stance must be a string")
        if item.stance not in {"support", "contradict", "unknown"}:
            raise ValueError("stance must be support, contradict, or unknown")
        if isinstance(item.confidence, bool) or not isinstance(item.confidence, (int, float)):
            raise TypeError("confidence must be an int or float")
        AlMizanGovernance._unit_interval(item.confidence, "confidence")

    @staticmethod
    def _normalize_claim(claim: str) -> str:
        """Normalize whitespace and case only; do not use fuzzy semantic matching."""
        return " ".join(claim.split()).casefold()

    def assess(
        self,
        evidence: Iterable[EvidenceItem],
        claim: Optional[str] = None,
    ) -> EvidenceAssessment:
        """Assess evidence without inventing facts or consulting a language model.

        When a target claim is supplied, only evidence explicitly bound to that
        exact claim (after whitespace/case normalization) is eligible.
        Evidence IDs must be unique within an assessment so duplicated records
        cannot silently influence ranking or conflict detection.
        """
        if evidence is None:
            raise TypeError("evidence cannot be None")
        if claim is not None and (not isinstance(claim, str) or not claim.strip()):
            raise ValueError("claim must be a non-empty string when supplied")
        items = list(evidence)
        for item in items:
            self._validate_item(item)

        evidence_ids = [item.evidence_id for item in items]
        if len(evidence_ids) != len(set(evidence_ids)):
            raise ValueError("evidence_id values must be unique within an assessment")

        normalized_claim = self._normalize_claim(claim) if claim is not None else None
        eligible = [
            item for item in items
            if not item.superseded
            and item.confidence >= self.min_confidence
            and (item.verified or not self.require_verified)
            and (
                normalized_claim is None
                or (
                    bool(item.claim.strip())
                    and self._normalize_claim(item.claim) == normalized_claim
                )
            )
        ]
        rejected = len(items) - len(eligible)
        if not eligible:
            reason = (
                "no_current_verified_evidence_bound_to_claim_meets_threshold"
                if normalized_claim is not None
                else "no_current_verified_evidence_meets_threshold"
            )
            return EvidenceAssessment(
                EvidenceDecision.ABSTAIN, None, 0, rejected, reason,
            )

        # Stance is trusted host metadata, not inferred from quote wording.
        verified_eligible = [item for item in eligible if item.verified]
        has_support = any(item.stance == "support" for item in verified_eligible)
        has_contradiction = any(item.stance == "contradict" for item in verified_eligible)

        if has_support and has_contradiction:
            return EvidenceAssessment(
                EvidenceDecision.CONFLICT, None, len(eligible), rejected,
                "eligible_verified_evidence_has_conflicting_stances",
            )
        if has_contradiction and not has_support:
            return EvidenceAssessment(
                EvidenceDecision.ABSTAIN, None, len(eligible), rejected,
                "no_verified_supporting_stance_for_claim",
            )

        supporting = [item for item in verified_eligible if item.stance == "support"]
        if len(supporting) >= 2:
            ranked_support = sorted(
                supporting, key=lambda item: (-item.confidence, item.evidence_id)
            )
            return EvidenceAssessment(
                EvidenceDecision.ACCEPT, ranked_support[0], len(eligible), rejected,
                "multiple_verified_support_stances_agree",
            )

        # Deterministic legacy margin behavior remains for unknown stance and
        # single-support cases; confidence proximity alone is not semantic proof.
        ranked = sorted(eligible, key=lambda item: (-item.confidence, item.evidence_id))
        if len(ranked) > 1:
            margin = ranked[0].confidence - ranked[1].confidence
            if margin < self.min_margin:
                return EvidenceAssessment(
                    EvidenceDecision.CONFLICT, None, len(eligible), rejected,
                    "top_evidence_confidence_margin_too_small",
                )

        return EvidenceAssessment(
            EvidenceDecision.ACCEPT, ranked[0], len(eligible), rejected,
            "strongest_current_verified_evidence_selected",
        )
