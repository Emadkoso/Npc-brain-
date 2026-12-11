import json

from sentience import (
    Decision,
    Evidence,
    KnowledgeNode,
    NPCBrain,
    Relationship,
    TII20,
    TIIEngine,
    UniversalCognitiveArchitecture,
    WorldObservation,
)


def test_tii_engine_records_knowledge_evidence_and_change():
    engine = TIIEngine(seed=7)
    evidence = Evidence(source="sensor", evidence_level="verified_fact", confidence=0.9)
    node = engine.observe(
        "gate",
        {"open": False},
        source="sensor",
        evidence_level="verified_fact",
        confidence=0.9,
    )
    engine.observe(
        "gate",
        {"open": True},
        source="sensor",
        evidence_level="verified_fact",
        confidence=0.95,
    )
    relation = engine.connect(
        "gate",
        "affects",
        "route",
        evidence=[evidence],
        confidence=0.8,
        verified=True,
    )

    assert isinstance(node, KnowledgeNode)
    assert engine.knowledge_nodes["gate"].properties["open"] is True
    assert isinstance(relation, Relationship)
    assert len(engine.temporal_memory) == 1


def test_tii_prediction_decision_and_json_round_trip():
    engine = TIIEngine(seed=3)
    prediction = engine.record_prediction(
        statement="Route is safe if gate stays open",
        domain="navigation",
        target_variable="route_safe",
        forecast_horizon="next 10 steps",
        probability=0.75,
        conditions={"gate_open": True},
        resolution_criteria={"target": True},
        confidence=0.8,
    )
    decision = engine.make_decision(
        goal="cross route",
        alternatives=[{"option": "wait"}, {"option": "cross"}],
        chosen_option="cross",
        reasons=["gate open"],
    )
    engine.resolve_prediction(prediction.prediction_id, True, error_measurement=0.25)
    engine.evaluate_decision(decision.decision_id, "crossed safely")

    restored = TIIEngine.from_dict(json.loads(json.dumps(engine.to_dict())))
    assert isinstance(restored.predictions[prediction.prediction_id], object)
    assert restored.predictions[prediction.prediction_id].status == "resolved"
    assert isinstance(restored.decisions[decision.decision_id], Decision)


def test_tii_persistence_loads_existing_state(tmp_path):
    path = tmp_path / "tii.json"
    engine = TIIEngine(seed=5)
    engine.observe("cache", {"charged": True}, source="sensor")
    engine.save(path)

    restored = TIIEngine(seed=99, persistence_path=str(path))
    assert restored.knowledge_nodes["cache"].properties["charged"] is True


def test_tii_public_architecture_aliases_and_brain_integration():
    assert TII20 is TIIEngine
    assert UniversalCognitiveArchitecture is TIIEngine

    brain = NPCBrain(seed=11)
    brain.step(
        WorldObservation(
            step=1,
            position=(1, 2),
            energy=80,
            max_energy=100,
            active_goal=(5, 5),
            scenario_name="tii-test",
        )
    )
    snapshot = brain.get_debug_snapshot()
    assert "tii" in snapshot
    assert snapshot["tii"]["node_count"] >= 1

    restored = NPCBrain.from_dict(json.loads(json.dumps(brain.to_dict())))
    assert restored.tii.working_memory["goal"] == "(5, 5)"
