from sentience import Brain


def test_identical_input_produces_identical_decision_one_hundred_times():
    decisions = []
    for _ in range(100):
        brain = Brain(personality="cautious guard")
        brain.observe("a player approaches with a sword drawn")
        decisions.append(brain.think())

    assert all(decision == decisions[0] for decision in decisions[1:])
