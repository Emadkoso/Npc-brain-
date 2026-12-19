"""Burhan — The Evidence Kernel."""

from burhan.al_mizan import AlMizanGovernance, EvidenceAssessment, EvidenceDecision, EvidenceItem
from burhan.qms_methqal import QMSMethqal
from burhan.gate import BurhanGate, GateDecision, GateVerdict
from burhan.verification import SemanticVerdict, make_llm_semantic_checker, verify
from burhan.embodied import EmbodiedDecision, EmbodiedFeedback, EmbodiedObservation, UniversalEmbodiedAdapter
from burhan.covenant import CovenantAuditEvent, CovenantKernel, CovenantVerdict
from burhan.covenant_audit import SQLiteAuditStore
from burhan.anti_stuck import AntiStuckMonitor
from burhan.audit import AuditTrail
from burhan.beliefs import BeliefStore, EvidenceTracker
from burhan.brain import Brain, NPCBrain, act, observe, think
from burhan.discovery import DiscoveredLaw, LawTerm, SymbolicLawDiscovery
from burhan.experiment_selection import ExperimentRecommendation, recommend_discriminating_experiments
from burhan.scheduler import StaggeredScheduler
from burhan.homeostasis import HomeostasisController, HomeostasisState
from burhan.meta import MetaIntervention, MetaMonitor
from burhan.native_bridge import NativeBatchRunner, NativeNPCBrain, is_native_available
from burhan.navigator import Navigator, PlanResult
from burhan.prediction import PredictionEngine
from burhan.registry import ToolRegistry
from burhan.universal_agent import AgentTool, OpenAICompatibleChatAdapter, UniversalAgentBrain
from burhan.self_model import SelfModel
from burhan.types import (
    ActionType, BeliefCell, BudgetConfig, CellPerception, Coord, NPCCommand,
    OverlayType, SignClaim, SourceTrust, SourceType, TileType, WorldObservation,
)
from burhan.tii import (
    TIIEngine, TII20, UniversalCognitiveArchitecture, MemoryEngine,
    KnowledgeGraphEngine, EvidenceIntelligence, TemporalStateEngine,
    ScenarioEngine, PredictionLedger, DecisionEngine, ExecutionEngine,
    MetaCognitionEngine, Evidence, KnowledgeNode, Relationship, Prediction,
    Decision,
)

__version__ = "2.0.0"
__old_name__ = "sentience"

AgentBrain = UniversalAgentBrain
from burhan.truth.verifier import TruthVerifier

__all__ = [
    "AgentBrain", "QMSMethqal", "BurhanGate", "GateDecision", "GateVerdict", "TruthVerifier", "CovenantKernel", "CovenantVerdict",
    "CovenantAuditEvent", "SQLiteAuditStore", "UniversalEmbodiedAdapter",
    "EmbodiedObservation", "EmbodiedDecision", "EmbodiedFeedback",
    "AlMizanGovernance", "EvidenceAssessment", "EvidenceDecision", "EvidenceItem",
    "verify", "SemanticVerdict", "make_llm_semantic_checker",
    "SymbolicLawDiscovery", "DiscoveredLaw", "LawTerm",
    "ExperimentRecommendation", "recommend_discriminating_experiments",
    "TIIEngine", "UniversalAgentBrain", "OpenAICompatibleChatAdapter", "AgentTool",
    "TII20", "UniversalCognitiveArchitecture", "MemoryEngine",
    "KnowledgeGraphEngine", "EvidenceIntelligence", "TemporalStateEngine",
    "ScenarioEngine", "PredictionLedger", "DecisionEngine", "ExecutionEngine",
    "MetaCognitionEngine", "Evidence", "KnowledgeNode", "Relationship",
    "Prediction", "Decision", "NPCBrain", "Brain", "AuditTrail", "observe",
    "think", "act", "NativeNPCBrain", "NativeBatchRunner", "is_native_available",
    "StaggeredScheduler", "BeliefStore", "EvidenceTracker",
    "HomeostasisController", "HomeostasisState", "Navigator", "PlanResult",
    "AntiStuckMonitor", "PredictionEngine", "SelfModel", "MetaMonitor",
    "MetaIntervention", "ToolRegistry", "ActionType", "BeliefCell", "BudgetConfig",
    "CellPerception", "Coord", "NPCCommand", "OverlayType", "SignClaim",
    "SourceTrust", "SourceType", "TileType", "WorldObservation",
]
