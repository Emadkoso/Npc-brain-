"""SENTIENCE — Game NPC Cognitive SDK (zero external runtime dependencies)."""

from sentience.anti_stuck import AntiStuckMonitor
from sentience.audit import AuditTrail
from sentience.beliefs import BeliefStore, EvidenceTracker
from sentience.brain import Brain, NPCBrain, act, observe, think
from sentience.scheduler import StaggeredScheduler
from sentience.homeostasis import HomeostasisController, HomeostasisState
from sentience.meta import MetaIntervention, MetaMonitor
from sentience.native_bridge import NativeBatchRunner, NativeNPCBrain, is_native_available
from sentience.navigator import Navigator, PlanResult
from sentience.prediction import PredictionEngine
from sentience.registry import ToolRegistry
from sentience.self_model import SelfModel
from sentience.types import (
    ActionType,
    BeliefCell,
    BudgetConfig,
    CellPerception,
    Coord,
    NPCCommand,
    OverlayType,
    SignClaim,
    SourceTrust,
    SourceType,
    TileType,
    WorldObservation,
)
from sentience.tii import (
    TIIEngine,
    TII20,
    UniversalCognitiveArchitecture,
    MemoryEngine,
    KnowledgeGraphEngine,
    EvidenceIntelligence,
    TemporalStateEngine,
    ScenarioEngine,
    PredictionLedger,
    DecisionEngine,
    ExecutionEngine,
    MetaCognitionEngine,
    Evidence,
    KnowledgeNode,
    Relationship,
    Prediction,
    Decision,
)

__version__ = "1.5.0"

__all__ = [
    "TIIEngine",
    "TII20",
    "UniversalCognitiveArchitecture",
    "MemoryEngine",
    "KnowledgeGraphEngine",
    "EvidenceIntelligence",
    "TemporalStateEngine",
    "ScenarioEngine",
    "PredictionLedger",
    "DecisionEngine",
    "ExecutionEngine",
    "MetaCognitionEngine",
    "Evidence",
    "KnowledgeNode",
    "Relationship",
    "Prediction",
    "Decision",
    "NPCBrain",
    "Brain",
    "AuditTrail",
    "observe",
    "think",
    "act",
    "NativeNPCBrain",
    "NativeBatchRunner",
    "is_native_available",
    "StaggeredScheduler",
    "BeliefStore",
    "EvidenceTracker",
    "HomeostasisController",
    "HomeostasisState",
    "Navigator",
    "PlanResult",
    "AntiStuckMonitor",
    "PredictionEngine",
    "SelfModel",
    "MetaMonitor",
    "MetaIntervention",
    "ToolRegistry",
    "ActionType",
    "BeliefCell",
    "BudgetConfig",
    "CellPerception",
    "Coord",
    "NPCCommand",
    "OverlayType",
    "SignClaim",
    "SourceTrust",
    "SourceType",
    "TileType",
    "WorldObservation",
]
