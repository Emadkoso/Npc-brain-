import math
import pytest

from burhan.al_mizan import (
    AlMizanGovernance,
    EvidenceDecision,
    EvidenceItem,
)


def item(eid="e1", confidence=0.95, verified=True, superseded=False, stance="unknown", quote="supporting quote"):
    return EvidenceItem(
        eid, "source:" + eid, quote, confidence, verified, superseded,
        stance=stance,
    )


def test_accepts_current_verified_evidence():
    result = AlMizanGovernance().assess([item()])
    assert result.decision is EvidenceDecision.ACCEPT
    assert result.selected.evidence_id == "e1"
    assert result.eligible_count == 1


def test_abstains_when_evidence_is_missing_or_unverified():
    policy = AlMizanGovernance()
    assert policy.assess([]).decision is EvidenceDecision.ABSTAIN
    result = policy.assess([item(verified=False)])
    assert result.decision is EvidenceDecision.ABSTAIN
    assert result.selected is None


def test_abstains_on_superseded_or_low_confidence_evidence():
    result = AlMizanGovernance().assess([
        item("old", superseded=True),
        item("weak", confidence=0.79),
    ])
    assert result.decision is EvidenceDecision.ABSTAIN
    assert result.rejected_count == 2


def test_two_close_verified_supporting_sources_are_accepted():
    result = AlMizanGovernance(min_margin=0.1).assess([
        item("a", confidence=0.92, stance="support"),
        item("b", confidence=0.90, stance="support"),
    ])
    assert result.decision is EvidenceDecision.ACCEPT
    assert result.selected.evidence_id == "a"
    assert result.reason == "multiple_verified_support_stances_agree"


def test_paraphrased_agreeing_sources_are_accepted_by_host_stance():
    result = AlMizanGovernance(min_margin=0.1).assess([
        item("a", confidence=0.91, stance="support", quote="The service is available."),
        item("b", confidence=0.90, stance="support", quote="Users can access the service now."),
    ])
    assert result.decision is EvidenceDecision.ACCEPT
    assert result.eligible_count == 2


def test_verified_support_and_contradiction_return_conflict():
    result = AlMizanGovernance().assess([
        item("support", confidence=0.99, stance="support"),
        item("contradict", confidence=0.98, stance="contradict"),
    ])
    assert result.decision is EvidenceDecision.CONFLICT
    assert result.reason == "eligible_verified_evidence_has_conflicting_stances"


def test_contradiction_without_verified_support_abstains():
    result = AlMizanGovernance().assess([
        item("contradict", confidence=0.99, stance="contradict"),
    ])
    assert result.decision is EvidenceDecision.ABSTAIN


def test_unknown_stance_keeps_legacy_margin_behavior():
    result = AlMizanGovernance(min_margin=0.1).assess([
        item("a", confidence=0.92, stance="unknown"),
        item("b", confidence=0.88, stance="unknown"),
    ])
    assert result.decision is EvidenceDecision.CONFLICT
    assert result.reason == "top_evidence_confidence_margin_too_small"


@pytest.mark.parametrize("stance", ["", "SUPPORT", "deny", None, True])
def test_rejects_invalid_stance_values(stance):
    with pytest.raises((ValueError, TypeError)):
        AlMizanGovernance().assess([item(stance=stance)])


def test_unverified_stances_do_not_override_verified_evidence():
    result = AlMizanGovernance(require_verified=False).assess([
        item("support", confidence=0.99, stance="support"),
        item("unverified-contradiction", confidence=0.81, verified=False, stance="contradict"),
    ])
    assert result.decision is EvidenceDecision.ACCEPT
    assert result.selected.evidence_id == "support"


def test_reports_conflict_when_top_evidence_is_too_close():
    result = AlMizanGovernance(min_margin=0.1).assess([
        item("a", confidence=0.92),
        item("b", confidence=0.88),
    ])
    assert result.decision is EvidenceDecision.CONFLICT
    assert result.selected is None


def test_selects_clear_winner_deterministically():
    result = AlMizanGovernance().assess([
        item("lower", confidence=0.82),
        item("winner", confidence=0.98),
    ])
    assert result.decision is EvidenceDecision.ACCEPT
    assert result.selected.evidence_id == "winner"


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), -0.1, 1.1])
def test_rejects_invalid_confidence(value):
    with pytest.raises(ValueError):
        AlMizanGovernance().assess([item(confidence=value)])


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -0.01, 1.01])
def test_rejects_invalid_policy_threshold(value):
    with pytest.raises(ValueError):
        AlMizanGovernance(min_confidence=value)


@pytest.mark.parametrize("parameter", ["min_confidence", "min_margin"])
@pytest.mark.parametrize("value", [True, False])
def test_rejects_boolean_policy_thresholds(parameter, value):
    with pytest.raises(ValueError, match="not bool"):
        AlMizanGovernance(**{parameter: value})


def test_numeric_policy_thresholds_preserve_existing_behavior():
    policy = AlMizanGovernance(min_confidence=0.8, min_margin=0.1)
    assert policy.min_confidence == 0.8
    assert policy.min_margin == 0.1


def test_rejects_non_boolean_trust_flags():
    with pytest.raises(TypeError):
        AlMizanGovernance().assess([
            EvidenceItem("e", "src", "quote", 0.9, "yes")
        ])


def test_unverified_evidence_can_only_be_allowed_explicitly():
    result = AlMizanGovernance(require_verified=False).assess([
        item(verified=False)
    ])
    assert result.decision is EvidenceDecision.ACCEPT


def test_claim_binding_excludes_evidence_for_another_claim():
    matching = EvidenceItem("match", "source:match", "quote", 0.91, True, claim="The gate is open")
    unrelated = EvidenceItem("other", "source:other", "quote", 0.99, True, claim="The gate is closed")
    result = AlMizanGovernance().assess([unrelated, matching], claim="  THE gate   is open ")
    assert result.decision is EvidenceDecision.ACCEPT
    assert result.selected.evidence_id == "match"
    assert result.eligible_count == 1
    assert result.rejected_count == 1


def test_claim_binding_abstains_when_no_evidence_matches():
    result = AlMizanGovernance().assess(
        [EvidenceItem("e", "src", "quote", 0.99, True, claim="different claim")],
        claim="requested claim",
    )
    assert result.decision is EvidenceDecision.ABSTAIN
    assert result.selected is None
    assert result.rejected_count == 1
    assert result.reason == "no_current_verified_evidence_bound_to_claim_meets_threshold"


def test_claim_binding_rejects_unbound_evidence():
    result = AlMizanGovernance().assess([item()], claim="specific claim")
    assert result.decision is EvidenceDecision.ABSTAIN
    assert result.rejected_count == 1


def test_duplicate_evidence_ids_are_rejected():
    with pytest.raises(ValueError, match="unique"):
        AlMizanGovernance().assess([item("same"), item("same")])


@pytest.mark.parametrize("claim", ["", "   "])
def test_claim_binding_rejects_empty_claim(claim):
    with pytest.raises(ValueError, match="claim"):
        AlMizanGovernance().assess([item()], claim=claim)


def test_legacy_unbound_assessment_remains_compatible():
    assert AlMizanGovernance().assess([item()]).decision is EvidenceDecision.ACCEPT
