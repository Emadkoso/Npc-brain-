from sentience import Brain


def test_every_thought_is_recorded_and_act_updates_its_status():
    brain = Brain(personality="merchant")
    brain.observe("a player stole an apple")

    first = brain.think()
    second = brain.think()
    before_action = brain.audit_trail()

    assert len(before_action) == 2
    assert [record["status"] for record in before_action] == ["decided", "decided"]
    assert before_action[0]["decision"] == first
    assert before_action[1]["decision"] == second

    brain.act(second)

    after_action = brain.audit_trail()
    assert [record["status"] for record in after_action] == ["decided", "acted"]


def test_audit_trail_returns_detached_records():
    brain = Brain()
    brain.observe("the guard approaches")
    decision = brain.think()
    brain.act(decision)

    records = brain.audit_trail()
    records[0]["decision"]["action"] = "tampered"

    assert brain.audit_trail()[0]["decision"]["action"] == "greet"
