import pytest

from sentience import Brain, act, observe, think


def test_guard_warns_when_weapon_threat_is_observed():
    brain = Brain(personality="cautious guard")
    brain.observe("a player approaches with a sword drawn")

    decision = brain.think()

    assert decision == {
        "action": "warn",
        "confidence": 0.87,
        "reasoning": ["Threat cues (drawn, sword) activate the guard response."],
        "evidence": [
            "a player approaches with a sword drawn",
            "Matched threat cues: drawn, sword",
        ],
    }


def test_merchant_confronts_theft():
    brain = Brain(personality="merchant")
    brain.observe("a player stole an apple")

    assert brain.think()["action"] == "confront"


def test_child_flees_from_a_threat():
    brain = Brain(personality="child")
    brain.observe("a weapon is nearby")

    assert brain.think()["action"] == "flee"


def test_scholar_investigates_a_threat():
    brain = Brain(personality="scholar")
    brain.observe("someone attacks the gate")

    assert brain.think()["action"] == "investigate"


def test_social_approach_is_greeted():
    brain = Brain(personality="cautious guard")
    brain.observe("a player approaches the gate")

    assert brain.think()["action"] == "greet"


def test_unknown_event_uses_observe_fallback():
    brain = Brain()
    brain.observe("the lantern is blue")

    assert brain.think()["action"] == "observe"


def test_observe_rejects_empty_event():
    with pytest.raises(ValueError, match="must not be empty"):
        Brain().observe("  ")


def test_think_requires_an_observation():
    with pytest.raises(RuntimeError, match="Observe an event"):
        Brain().think()


def test_act_requires_the_latest_decision():
    brain = Brain()
    brain.observe("a player approaches")
    decision = brain.think()
    brain.observe("the market is quiet")

    with pytest.raises(RuntimeError, match="Think about an event"):
        brain.act(decision)


def test_module_level_functions_wrap_the_public_api():
    brain = Brain(personality="guard")

    observe(brain, "a sword is drawn")
    decision = think(brain)
    act(brain, decision)

    assert decision["action"] == "warn"
    assert brain.audit_trail()[0]["status"] == "acted"


def test_action_rejects_a_modified_decision():
    brain = Brain()
    brain.observe("a player approaches")
    decision = brain.think()
    decision["action"] = "attack"

    with pytest.raises(ValueError, match="does not match"):
        brain.act(decision)
