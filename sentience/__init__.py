"""SENTIENCE — Game NPC Cognitive SDK (zero external runtime dependencies)."""

from sentience.anti_stuck import AntiStuckMonitor
from sentience.beliefs import BeliefStore, EvidenceTracker
from sentience.brain import NPCBrain
from sentience.scheduler import StaggeredScheduler
from sentience.homeostasis import HomeostasisController, HomeostasisState
from sentience.meta import MetaIntervention, MetaMonitor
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

__version__ = "1.0.1"

__all__ = [
    "NPCBrain",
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
