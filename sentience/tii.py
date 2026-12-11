"""TII 2.0 universal cognitive engine.

The implementation is deliberately domain-independent and standard-library-only.
It provides bounded working memory, append-only episodic/event records, a small
knowledge graph, evidence tracking, conditional predictions, decisions, and
JSON-compatible persistence.
"""

from __future__ import annotations

import json
import math
import time
from collections import defaultdict, deque
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Deque, Dict, Iterable, List, Optional


@dataclass
class Evidence:
    source: str
    evidence_level: str = "source_reported"
    confidence: float = 0.5
    observed_at: float = field(default_factory=time.time)
    ingested_at: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        self.confidence = max(0.0, min(1.0, float(self.confidence)))


@dataclass
class KnowledgeNode:
    node_id: str
    node_type: str
    properties: Dict[str, Any] = field(default_factory=dict)
    evidence: List[Evidence] = field(default_factory=list)
    confidence: float = 0.5
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        self.confidence = max(0.0, min(1.0, float(self.confidence)))


@dataclass
class Relationship:
    relationship_id: str
    source_id: str
    relation_type: str
    target_id: str
    evidence: List[Evidence] = field(default_factory=list)
    confidence: float = 0.5
    recorded_at: float = field(default_factory=time.time)
    valid_from: Optional[float] = None
    valid_until: Optional[float] = None
    verified: bool = False

    def __post_init__(self) -> None:
        self.confidence = max(0.0, min(1.0, float(self.confidence)))


@dataclass
class Prediction:
    prediction_id: str
    statement: str
    domain: str
    target_variable: str
    forecast_horizon: Any
    probability: Optional[float]
    conditions: Dict[str, Any]
    resolution_criteria: Dict[str, Any]
    evidence_used: List[Evidence]
    confidence: float
    status: str = "open"
    actual_outcome: Any = None
    resolution_date: Optional[float] = None
    error_measurement: Optional[float] = None
    created_at: float = field(default_factory=time.time)


@dataclass
class Decision:
    decision_id: str
    goal: str
    alternatives: List[Dict[str, Any]]
    constraints: Dict[str, Any]
    evidence_used: List[Evidence]
    assumptions: Dict[str, Any]
    risks: Dict[str, Any]
    chosen_option: str
    reasons: List[str]
    reversible: bool
    outcome: Any = None
    evaluated_at: Optional[float] = None
    created_at: float = field(default_factory=time.time)


class TIIEngine:
    """Persistent, domain-independent cognitive state for TII 2.0."""

    version = "2.0"

    def __init__(
        self,
        seed: int = 0,
        memory_limit: int = 10000,
        persistence_path: Optional[str] = None,
    ) -> None:
        self.seed = seed
        self.memory_limit = max(1, int(memory_limit))
        self.persistence_path = Path(persistence_path) if persistence_path else None
        self.created_at = time.time()
        self.working_memory: Dict[str, Any] = {}
        self.episodic_memory: Deque[Dict[str, Any]] = deque(maxlen=self.memory_limit)
        self.semantic_memory: Dict[str, KnowledgeNode] = {}
        self.procedural_memory: Dict[str, Dict[str, Any]] = {}
        self.temporal_memory: Deque[Dict[str, Any]] = deque(maxlen=self.memory_limit)
        self.evidence_memory: Dict[str, Evidence] = {}
        self.knowledge_nodes: Dict[str, KnowledgeNode] = {}
        self.relationships: Dict[str, Relationship] = {}
        self.predictions: Dict[str, Prediction] = {}
        self.decisions: Dict[str, Decision] = {}
        self.system_logs: Deque[Dict[str, Any]] = deque(maxlen=self.memory_limit)
        self.events: Deque[Dict[str, Any]] = deque(maxlen=self.memory_limit)
        self._sequence = 0
        if self.persistence_path is not None:
            self.persistence_path.parent.mkdir(parents=True, exist_ok=True)
            if self.persistence_path.exists():
                data = json.loads(
                    self.persistence_path.read_text(encoding="utf-8")
                )
                restored = self.from_dict(data)
                self.__dict__.update(restored.__dict__)

    def _id(self, prefix: str) -> str:
        self._sequence += 1
        return f"{prefix}-{self._sequence}"

    def set_goal(self, goal: str, context: Optional[Dict[str, Any]] = None) -> None:
        self.working_memory["goal"] = str(goal)
        self.working_memory["context"] = dict(context or {})

    def observe(
        self,
        entity_id: str,
        properties: Optional[Dict[str, Any]] = None,
        source: str = "observation",
        evidence_level: str = "source_reported",
        confidence: float = 0.5,
        node_type: str = "Entity",
        event_time: Optional[float] = None,
    ) -> KnowledgeNode:
        now = time.time()
        evidence = Evidence(
            source=source,
            evidence_level=evidence_level,
            confidence=confidence,
            observed_at=event_time if event_time is not None else now,
        )
        evidence_key = f"{source}:{entity_id}:{json.dumps(properties or {}, sort_keys=True, default=str)}"
        self.evidence_memory[evidence_key] = evidence

        existing = self.knowledge_nodes.get(entity_id)
        if existing is None:
            node = KnowledgeNode(
                node_id=entity_id,
                node_type=node_type,
                properties=dict(properties or {}),
                evidence=[evidence],
                confidence=confidence,
                created_at=now,
                updated_at=now,
            )
            self.knowledge_nodes[entity_id] = node
            self.semantic_memory[entity_id] = node
        else:
            previous = dict(existing.properties)
            existing.properties.update(properties or {})
            existing.evidence.append(evidence)
            existing.confidence = max(existing.confidence, confidence)
            existing.updated_at = now
            self._record_temporal(entity_id, previous, dict(existing.properties), now)
            node = existing
        self._record_event("observation", entity_id, dict(properties or {}), evidence, now)
        return node

    def connect(
        self,
        source_id: str,
        relation_type: str,
        target_id: str,
        evidence: Optional[Iterable[Evidence]] = None,
        confidence: float = 0.5,
        valid_from: Optional[float] = None,
        valid_until: Optional[float] = None,
        verified: bool = False,
    ) -> Relationship:
        relationship_id = self._id("relationship")
        relation = Relationship(
            relationship_id=relationship_id,
            source_id=source_id,
            relation_type=relation_type,
            target_id=target_id,
            evidence=list(evidence or []),
            confidence=confidence,
            valid_from=valid_from,
            valid_until=valid_until,
            verified=verified,
        )
        self.relationships[relationship_id] = relation
        return relation

    def _record_temporal(
        self,
        entity_id: str,
        previous: Dict[str, Any],
        current: Dict[str, Any],
        at: float,
    ) -> None:
        changed = {
            key: {"before": previous.get(key), "after": current.get(key)}
            for key in sorted(set(previous) | set(current))
            if previous.get(key) != current.get(key)
        }
        if changed:
            self.temporal_memory.append(
                {"entity_id": entity_id, "changed": changed, "recorded_at": at}
            )

    def _record_event(
        self,
        event_type: str,
        entity_id: str,
        data: Dict[str, Any],
        evidence: Evidence,
        at: float,
    ) -> None:
        record = {
            "event_id": self._id("event"),
            "event_type": event_type,
            "entity_id": entity_id,
            "data": data,
            "evidence": asdict(evidence),
            "recorded_at": at,
        }
        self.events.append(record)
        self.episodic_memory.append(record)

    def record_procedure(
        self,
        name: str,
        steps: List[str],
        success_criteria: Optional[Dict[str, Any]] = None,
        failure_conditions: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        procedure = {
            "name": name,
            "steps": list(steps),
            "success_criteria": dict(success_criteria or {}),
            "failure_conditions": list(failure_conditions or []),
            "uses": 0,
            "successes": 0,
            "failures": 0,
            "updated_at": time.time(),
        }
        self.procedural_memory[name] = procedure
        return procedure

    def record_prediction(
        self,
        statement: str,
        domain: str,
        target_variable: str,
        forecast_horizon: Any,
        probability: Optional[float],
        conditions: Optional[Dict[str, Any]],
        resolution_criteria: Optional[Dict[str, Any]],
        evidence_used: Optional[List[Evidence]] = None,
        confidence: float = 0.5,
    ) -> Prediction:
        if probability is not None:
            if not math.isfinite(probability):
                raise ValueError("probability must be finite")
            probability = max(0.0, min(1.0, float(probability)))
        prediction = Prediction(
            prediction_id=self._id("prediction"),
            statement=statement,
            domain=domain,
            target_variable=target_variable,
            forecast_horizon=forecast_horizon,
            probability=probability,
            conditions=dict(conditions or {}),
            resolution_criteria=dict(resolution_criteria or {}),
            evidence_used=list(evidence_used or []),
            confidence=max(0.0, min(1.0, float(confidence))),
        )
        self.predictions[prediction.prediction_id] = prediction
        return prediction

    def resolve_prediction(
        self,
        prediction_id: str,
        actual_outcome: Any,
        error_measurement: Optional[float] = None,
    ) -> Prediction:
        prediction = self.predictions[prediction_id]
        prediction.actual_outcome = actual_outcome
        prediction.resolution_date = time.time()
        prediction.status = "resolved"
        prediction.error_measurement = error_measurement
        return prediction

    def make_decision(
        self,
        goal: str,
        alternatives: List[Dict[str, Any]],
        chosen_option: str,
        reasons: Optional[List[str]] = None,
        constraints: Optional[Dict[str, Any]] = None,
        evidence_used: Optional[List[Evidence]] = None,
        assumptions: Optional[Dict[str, Any]] = None,
        risks: Optional[Dict[str, Any]] = None,
        reversible: bool = True,
    ) -> Decision:
        decision = Decision(
            decision_id=self._id("decision"),
            goal=goal,
            alternatives=list(alternatives),
            constraints=dict(constraints or {}),
            evidence_used=list(evidence_used or []),
            assumptions=dict(assumptions or {}),
            risks=dict(risks or {}),
            chosen_option=chosen_option,
            reasons=list(reasons or []),
            reversible=reversible,
        )
        self.decisions[decision.decision_id] = decision
        return decision

    def evaluate_decision(self, decision_id: str, outcome: Any) -> Decision:
        decision = self.decisions[decision_id]
        decision.outcome = outcome
        decision.evaluated_at = time.time()
        return decision

    def execute(
        self,
        action: Callable[[], Any],
        action_name: str = "action",
        test: Optional[Callable[[Any], bool]] = None,
    ) -> Dict[str, Any]:
        started = time.time()
        try:
            result = action()
            verified = bool(test(result)) if test is not None else None
            status = "success" if verified is not False else "verification_failed"
        except Exception as exc:
            result = None
            verified = False
            status = "failure"
            error = f"{type(exc).__name__}: {exc}"
        record = {
            "action": action_name,
            "status": status,
            "result": result,
            "verified": verified,
            "started_at": started,
            "finished_at": time.time(),
        }
        if status == "failure":
            record["error"] = error
        self.system_logs.append(record)
        return record

    def reset_episode(self) -> None:
        """Reset transient episode state while preserving learned knowledge."""
        self.working_memory = {}
        self.episodic_memory.clear()
        self.temporal_memory.clear()
        self.events.clear()
        self.system_logs.clear()

    def self_evaluate(self) -> Dict[str, Any]:
        unresolved = sum(
            1 for prediction in self.predictions.values() if prediction.status == "open"
        )
        contradictions = sum(
            1 for relationship in self.relationships.values()
            if relationship.relation_type == "contradicts"
        )
        return {
            "node_count": len(self.knowledge_nodes),
            "relationship_count": len(self.relationships),
            "open_predictions": unresolved,
            "contradictions": contradictions,
            "decision_count": len(self.decisions),
            "event_count": len(self.events),
            "verified_relationship_count": sum(
                1 for relationship in self.relationships.values() if relationship.verified
            ),
        }

    def consolidate(self) -> Dict[str, int]:
        """Consolidate useful working-state entries into episodic memory."""
        at = time.time()
        record = {
            "event_id": self._id("consolidation"),
            "event_type": "consolidation",
            "entity_id": "self",
            "data": dict(self.working_memory),
            "recorded_at": at,
        }
        self.events.append(record)
        self.episodic_memory.append(record)
        return {
            "events": len(self.events),
            "knowledge_nodes": len(self.knowledge_nodes),
            "relationships": len(self.relationships),
            "predictions": len(self.predictions),
            "decisions": len(self.decisions),
        }

    def get_snapshot(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "seed": self.seed,
            "created_at": self.created_at,
            "working_memory": dict(self.working_memory),
            "episodic_memory": [dict(record) for record in self.episodic_memory],
            "semantic_memory": [asdict(node) for node in self.semantic_memory.values()],
            "procedural_memory": dict(self.procedural_memory),
            "temporal_memory": [dict(record) for record in self.temporal_memory],
            "evidence_memory": [asdict(item) for item in self.evidence_memory.values()],
            "knowledge_nodes": [asdict(node) for node in self.knowledge_nodes.values()],
            "relationships": [asdict(item) for item in self.relationships.values()],
            "predictions": [asdict(item) for item in self.predictions.values()],
            "decisions": [asdict(item) for item in self.decisions.values()],
            "system_logs": [dict(record) for record in self.system_logs],
            "events": [dict(record) for record in self.events],
            "sequence": self._sequence,
            "self_evaluation": self.self_evaluate(),
        }

    def to_dict(self) -> Dict[str, Any]:
        return self.get_snapshot()

    def save(self, path: Optional[str] = None) -> Path:
        target = Path(path) if path else self.persistence_path
        if target is None:
            raise ValueError("No persistence path configured")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True), encoding="utf-8")
        return target

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TIIEngine":
        engine = cls(
            seed=int(data.get("seed", 0)),
            memory_limit=max(1, int(data.get("memory_limit", 10000))),
        )
        engine.created_at = float(data.get("created_at", engine.created_at))
        engine.working_memory = dict(data.get("working_memory", {}))

        for record in data.get("knowledge_nodes", data.get("semantic_memory", [])):
            evidence = [Evidence(**item) for item in record.get("evidence", [])]
            node = KnowledgeNode(
                node_id=record["node_id"],
                node_type=record["node_type"],
                properties=dict(record.get("properties", {})),
                evidence=evidence,
                confidence=float(record.get("confidence", 0.5)),
                created_at=float(record.get("created_at", time.time())),
                updated_at=float(record.get("updated_at", time.time())),
            )
            engine.knowledge_nodes[node.node_id] = node
            engine.semantic_memory[node.node_id] = node

        for record in data.get("relationships", []):
            engine.relationships[record["relationship_id"]] = Relationship(
                relationship_id=record["relationship_id"],
                source_id=record["source_id"],
                relation_type=record["relation_type"],
                target_id=record["target_id"],
                evidence=[Evidence(**item) for item in record.get("evidence", [])],
                confidence=float(record.get("confidence", 0.5)),
                recorded_at=float(record.get("recorded_at", time.time())),
                valid_from=record.get("valid_from"),
                valid_until=record.get("valid_until"),
                verified=bool(record.get("verified", False)),
            )
        for record in data.get("predictions", []):
            engine.predictions[record["prediction_id"]] = Prediction(
                **{
                    **record,
                    "evidence_used": [Evidence(**item) for item in record.get("evidence_used", [])],
                }
            )
        for record in data.get("decisions", []):
            engine.decisions[record["decision_id"]] = Decision(
                **{
                    **record,
                    "evidence_used": [Evidence(**item) for item in record.get("evidence_used", [])],
                }
            )

        engine.episodic_memory.extend(data.get("episodic_memory", []))
        engine.temporal_memory.extend(data.get("temporal_memory", []))
        engine.system_logs.extend(data.get("system_logs", []))
        engine.events.extend(data.get("events", []))
        engine.procedural_memory.update(data.get("procedural_memory", {}))
        engine.evidence_memory.update(
            {
                str(index): Evidence(**item)
                for index, item in enumerate(data.get("evidence_memory", []))
            }
        )
        engine._sequence = int(data.get("sequence", 0))
        return engine

    @classmethod
    def load(cls, path: str) -> "TIIEngine":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        engine = cls.from_dict(data)
        engine.persistence_path = Path(path)
        return engine


# Public names for architecture components and backward-friendly discovery.
MemoryEngine = TIIEngine
KnowledgeGraphEngine = TIIEngine
EvidenceIntelligence = TIIEngine
TemporalStateEngine = TIIEngine
ScenarioEngine = TIIEngine
PredictionLedger = TIIEngine
DecisionEngine = TIIEngine
ExecutionEngine = TIIEngine
MetaCognitionEngine = TIIEngine
UniversalCognitiveArchitecture = TIIEngine
TII20 = TIIEngine
