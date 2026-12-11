"""Core data types for SENTIENCE NPC Cognitive SDK.

Zero external dependencies — Python standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

Coord = Tuple[int, int]


class TileType(str, Enum):
    EMPTY = "empty"
    WALL = "wall"
    HAZARD = "hazard"
    GOAL = "goal"
    KEY = "key"
    DOOR = "door"
    CACHE = "cache"
    SIGN = "sign"
    PIT = "pit"
    RELAY = "relay"
    GATE = "gate"
    UNKNOWN = "unknown"


class OverlayType(str, Enum):
    NONE = "none"
    CRACK = "crack"
    FIRE = "fire"
    TRAP = "trap"


class SourceType(str, Enum):
    DIRECT = "direct"
    SIGN = "sign"
    RUMOR = "rumor"
    INFERRED = "inferred"


class ActionType(str, Enum):
    MOVE_N = "MOVE_N"
    MOVE_S = "MOVE_S"
    MOVE_E = "MOVE_E"
    MOVE_W = "MOVE_W"
    WAIT = "WAIT"
    INTERACT = "INTERACT"


ACTION_DELTAS: Dict[ActionType, Coord] = {
    ActionType.MOVE_N: (0, -1),
    ActionType.MOVE_S: (0, 1),
    ActionType.MOVE_E: (1, 0),
    ActionType.MOVE_W: (-1, 0),
    ActionType.WAIT: (0, 0),
    ActionType.INTERACT: (0, 0),
}

DELTA_TO_ACTION: Dict[Coord, ActionType] = {
    (0, -1): ActionType.MOVE_N,
    (0, 1): ActionType.MOVE_S,
    (1, 0): ActionType.MOVE_E,
    (-1, 0): ActionType.MOVE_W,
    (0, 0): ActionType.WAIT,
}


@dataclass
class SignClaim:
    kind: str  # e.g., "goal", "safe", "key", "hazard", "wall", "cache"
    x: int
    y: int


@dataclass
class CellPerception:
    x: int
    y: int
    tile_type: str = TileType.EMPTY.value
    overlay: Optional[str] = None
    sign_claim: Optional[SignClaim] = None
    sign_source: Optional[str] = None
    hazard_damage: Optional[float] = None
    relay_active: Optional[bool] = None
    gate_open: Optional[bool] = None


@dataclass
class WorldObservation:
    step: int
    position: Coord
    energy: float
    max_energy: float
    visible_cells: List[CellPerception] = field(default_factory=list)
    last_action_event: str = "none"  # moved | blocked | hazard | crack | trap | picked_key | unlocked_door | collected_cache | goal_reached | none
    last_damage: float = 0.0
    active_goal: Optional[Coord] = None
    has_key: bool = False
    goal_reached: bool = False
    scenario_name: str = "default"


@dataclass
class BeliefCell:
    coord: Coord
    tile_type: str
    overlay: Optional[str] = None
    sign_claim: Optional[SignClaim] = None
    sign_source: Optional[str] = None
    first_seen_step: int = 0
    last_seen_step: int = 0
    confidence: float = 1.0
    source_type: str = SourceType.DIRECT.value
    observed_damage: float = 0.0
    gate_open: Optional[bool] = None
    relay_active: Optional[bool] = None


@dataclass
class SourceTrust:
    source_id: str
    trust_score: float = 0.35
    claims_made: int = 0
    claims_supported: int = 0
    claims_contradicted: int = 0


@dataclass
class BudgetConfig:
    max_nodes_expanded_per_tick: int = 200
    max_belief_updates_per_tick: int = 50
    max_belief_size: int = 10000
    re_plan_interval: int = 5
    unbounded: bool = False
    max_tick_history: int = 1000
    max_error_history: int = 500
    max_prediction_outcomes: int = 2000
    max_pending_claims: int = 500
    claim_max_age_steps: int = 200
    local_uncertainty_radius: int = 5


@dataclass
class PredictionRecord:
    step: int
    action: ActionType
    current_pos: Coord
    expected_pos: Coord
    expected_passable: bool
    expected_damage: float = 0.0
    used_source: Optional[str] = None
    expected_confidence: float = 0.5


@dataclass
class PredictionErrorResult:
    step: int
    prediction_error: float
    cause: str  # belief_error | cost_error | source_error | none
    expected_pos: Coord
    actual_pos: Coord
    expected_damage: float
    actual_damage: float
    source_id: Optional[str] = None
    repaired_param: Optional[str] = None


@dataclass
class NPCCommand:
    action: ActionType
    target: Optional[Coord]
    intent_reason: str
    confidence: float
    stress: float
    is_escaping_stuck: bool
    algorithm_used: str = "A*"  # A* | BFS | WAIT | INTERACT | ESCAPE
    nodes_expanded: int = 0
    tick_time_ms: float = 0.0
    subgoal: str = "unknown"
    info_loss: bool = False
