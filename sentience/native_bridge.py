"""Zero-dependency Python ctypes bindings for the SENTIENCE C++17 native core.

Exposes:
- is_native_available() -> bool
- NativeNPCBrain: single-NPC wrapper compatible with WorldObservation / NPCCommand
- NativeBatchRunner: zero-overhead batch & time-sliced runner for 1,000+ NPCs
"""

from __future__ import annotations

import ctypes
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from sentience.types import ActionType, BudgetConfig, NPCCommand, WorldObservation

_TILE_MAP: Dict[str, int] = {
    "empty": 0,
    "wall": 1,
    "hazard": 2,
    "goal": 3,
    "key": 4,
    "door": 5,
    "cache": 6,
    "sign": 7,
    "pit": 8,
    "relay": 9,
    "gate": 10,
    "unknown": 11,
}

_OVERLAY_MAP: Dict[Optional[str], int] = {
    None: 0,
    "none": 0,
    "crack": 1,
    "fire": 2,
    "trap": 3,
}

_EVENT_MAP: Dict[str, int] = {
    "none": 0,
    "moved": 1,
    "blocked": 2,
    "hazard": 3,
    "crack": 4,
    "trap": 5,
    "picked_key": 6,
    "unlocked_door": 7,
    "collected_cache": 8,
    "goal_reached": 9,
}

_ACTION_LIST = (
    ActionType.MOVE_N,
    ActionType.MOVE_S,
    ActionType.MOVE_E,
    ActionType.MOVE_W,
    ActionType.WAIT,
    ActionType.INTERACT,
)

_ALGO_NAMES = ("A*", "A*_CACHED", "BFS", "WAIT", "INTERACT", "ESCAPE")


class SentienceCellInput(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_int32),
        ("y", ctypes.c_int32),
        ("tile_type", ctypes.c_uint8),
        ("overlay", ctypes.c_uint8),
        ("has_sign_claim", ctypes.c_uint8),
        ("sign_kind", ctypes.c_uint8),
        ("sign_x", ctypes.c_int32),
        ("sign_y", ctypes.c_int32),
        ("sign_source_id", ctypes.c_int32),
        ("hazard_damage", ctypes.c_float),
        ("relay_active", ctypes.c_uint8),
        ("gate_open", ctypes.c_uint8),
        ("reserved", ctypes.c_uint8 * 2),
    ]


class SentienceObservationInput(ctypes.Structure):
    _fields_ = [
        ("step", ctypes.c_int32),
        ("pos_x", ctypes.c_int32),
        ("pos_y", ctypes.c_int32),
        ("energy", ctypes.c_float),
        ("max_energy", ctypes.c_float),
        ("goal_x", ctypes.c_int32),
        ("goal_y", ctypes.c_int32),
        ("has_goal", ctypes.c_uint8),
        ("has_key", ctypes.c_uint8),
        ("goal_reached", ctypes.c_uint8),
        ("last_action_event", ctypes.c_uint8),
        ("last_damage", ctypes.c_float),
        ("visible_cell_count", ctypes.c_int32),
        ("visible_cells", ctypes.POINTER(SentienceCellInput)),
    ]


class SentienceCommandOutput(ctypes.Structure):
    _fields_ = [
        ("action", ctypes.c_uint8),
        ("algorithm_used", ctypes.c_uint8),
        ("is_escaping_stuck", ctypes.c_uint8),
        ("info_loss", ctypes.c_uint8),
        ("target_x", ctypes.c_int32),
        ("target_y", ctypes.c_int32),
        ("has_target", ctypes.c_uint8),
        ("cached_fast_hit", ctypes.c_uint8),
        ("reserved", ctypes.c_uint8 * 2),
        ("confidence", ctypes.c_float),
        ("stress", ctypes.c_float),
        ("uncertainty", ctypes.c_float),
        ("nodes_expanded", ctypes.c_int32),
        ("tick_time_ms", ctypes.c_double),
    ]


class SentienceBudgetConfig(ctypes.Structure):
    _fields_ = [
        ("max_nodes_expanded_per_tick", ctypes.c_int32),
        ("max_belief_updates_per_tick", ctypes.c_int32),
        ("max_belief_size", ctypes.c_int32),
        ("re_plan_interval", ctypes.c_int32),
        ("local_uncertainty_radius", ctypes.c_int32),
        ("lite_mode", ctypes.c_uint8),
        ("reserved", ctypes.c_uint8 * 3),
    ]


class SentienceBrainStats(ctypes.Structure):
    _fields_ = [
        ("total_ticks", ctypes.c_int32),
        ("belief_cell_count", ctypes.c_int32),
        ("false_trust_count", ctypes.c_int32),
        ("energy", ctypes.c_float),
        ("stress", ctypes.c_float),
        ("confidence", ctypes.c_float),
        ("uncertainty", ctypes.c_float),
        ("memory_pressure", ctypes.c_float),
        ("total_nodes_expanded", ctypes.c_int32),
        ("replans_per_episode", ctypes.c_int32),
        ("estimated_memory_bytes", ctypes.c_uint64),
    ]


def _find_library() -> Optional[Path]:
    root = Path(__file__).resolve().parent.parent
    candidates = [
        root / "sentience" / "core" / "native" / "build" / "libsentience_core.so",
        root / "sentience" / "core" / "native" / "build" / "libsentience_core.dylib",
        root / "sentience" / "core" / "native" / "build" / "sentience_core.dll",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


_LIB: Optional[ctypes.CDLL] = None


def _get_lib() -> ctypes.CDLL:
    global _LIB
    if _LIB is not None:
        return _LIB
    lib_path = _find_library()
    if lib_path is None:
        raise RuntimeError(
            "Native library libsentience_core not found. "
            "Build sentience/core/native/ with 'make'."
        )
    lib = ctypes.CDLL(str(lib_path))

    lib.sentience_default_config.restype = SentienceBudgetConfig
    lib.sentience_default_config.argtypes = []

    lib.sentience_brain_create.restype = ctypes.c_void_p
    lib.sentience_brain_create.argtypes = [ctypes.c_uint64, ctypes.c_float, ctypes.POINTER(SentienceBudgetConfig)]

    lib.sentience_brain_destroy.restype = None
    lib.sentience_brain_destroy.argtypes = [ctypes.c_void_p]

    lib.sentience_brain_reset_episode.restype = None
    lib.sentience_brain_reset_episode.argtypes = [ctypes.c_void_p, ctypes.c_float, ctypes.c_uint8]

    lib.sentience_brain_step.restype = None
    lib.sentience_brain_step.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(SentienceObservationInput),
        ctypes.POINTER(SentienceCommandOutput),
    ]

    lib.sentience_brain_step_cached_fast.restype = None
    lib.sentience_brain_step_cached_fast.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(SentienceObservationInput),
        ctypes.POINTER(SentienceCommandOutput),
    ]

    lib.sentience_brain_step_batch.restype = None
    lib.sentience_brain_step_batch.argtypes = [
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(SentienceObservationInput),
        ctypes.POINTER(SentienceCommandOutput),
        ctypes.c_int32,
        ctypes.c_uint8,
    ]

    lib.sentience_brain_step_batch_sliced.restype = ctypes.c_int32
    lib.sentience_brain_step_batch_sliced.argtypes = [
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(SentienceObservationInput),
        ctypes.POINTER(SentienceCommandOutput),
        ctypes.c_int32,
        ctypes.POINTER(ctypes.c_int32),
        ctypes.c_double,
        ctypes.c_uint8,
    ]

    lib.sentience_brain_get_stats.restype = None
    lib.sentience_brain_get_stats.argtypes = [ctypes.c_void_p, ctypes.POINTER(SentienceBrainStats)]

    lib.sentience_brain_get_source_trust.restype = ctypes.c_float
    lib.sentience_brain_get_source_trust.argtypes = [ctypes.c_void_p, ctypes.c_int32]

    _LIB = lib
    return lib


def is_native_available() -> bool:
    try:
        _get_lib()
        return True
    except Exception:
        return False


def _to_c_config(budget: Optional[BudgetConfig], lite_mode: bool = False) -> SentienceBudgetConfig:
    b = budget or BudgetConfig()
    cfg = SentienceBudgetConfig()
    cfg.max_nodes_expanded_per_tick = int(b.max_nodes_expanded_per_tick)
    cfg.max_belief_updates_per_tick = int(b.max_belief_updates_per_tick)
    cfg.max_belief_size = int(b.max_belief_size)
    cfg.re_plan_interval = int(b.re_plan_interval)
    cfg.local_uncertainty_radius = int(b.local_uncertainty_radius)
    cfg.lite_mode = 1 if lite_mode else 0
    return cfg


class NativeNPCBrain:
    """Drop-in C++17 accelerated NPCBrain wrapper."""

    def __init__(
        self,
        seed: int = 0,
        max_energy: float = 100.0,
        budget: Optional[BudgetConfig] = None,
        lite_mode: bool = False,
    ) -> None:
        self._lib = _get_lib()
        cfg = _to_c_config(budget, lite_mode=lite_mode)
        self._handle = self._lib.sentience_brain_create(int(seed), float(max_energy), ctypes.byref(cfg))
        if not self._handle:
            raise MemoryError("Failed to allocate native SentienceBrainHandle")
        self._source_ids: Dict[str, int] = {}
        self._cell_buf = (SentienceCellInput * 256)()
        self._obs_c = SentienceObservationInput()
        self._cmd_c = SentienceCommandOutput()

    def __del__(self) -> None:
        h = getattr(self, "_handle", None)
        if h and getattr(self, "_lib", None) is not None:
            self._lib.sentience_brain_destroy(h)
            self._handle = None

    def _intern_source(self, name: Optional[str]) -> int:
        if not name:
            return -1
        sid = self._source_ids.get(name)
        if sid is None:
            sid = len(self._source_ids)
            self._source_ids[name] = sid
        return sid

    def reset_episode(self, max_energy: float = 100.0, preserve_sources: bool = True) -> None:
        self._lib.sentience_brain_reset_episode(self._handle, float(max_energy), 1 if preserve_sources else 0)

    def step(self, obs: WorldObservation, use_cached_fast: bool = False) -> NPCCommand:
        n_cells = len(obs.visible_cells)
        if n_cells > len(self._cell_buf):
            self._cell_buf = (SentienceCellInput * n_cells)()

        for i, c in enumerate(obs.visible_cells):
            sc = self._cell_buf[i]
            sc.x = int(c.x)
            sc.y = int(c.y)
            sc.tile_type = _TILE_MAP.get(c.tile_type, 0)
            sc.overlay = _OVERLAY_MAP.get(c.overlay, 0)
            if c.sign_claim is not None:
                sc.has_sign_claim = 1
                sc.sign_kind = _TILE_MAP.get(c.sign_claim.kind, 0)
                sc.sign_x = int(c.sign_claim.x)
                sc.sign_y = int(c.sign_claim.y)
            else:
                sc.has_sign_claim = 0
                sc.sign_kind = 0
                sc.sign_x = 0
                sc.sign_y = 0
            sc.sign_source_id = self._intern_source(c.sign_source)
            sc.hazard_damage = float(c.hazard_damage) if c.hazard_damage is not None else 0.0
            sc.relay_active = 1 if c.relay_active else 0
            sc.gate_open = 1 if (c.gate_open is None or c.gate_open) else 0

        co = self._obs_c
        co.step = int(obs.step)
        co.pos_x = int(obs.position[0])
        co.pos_y = int(obs.position[1])
        co.energy = float(obs.energy)
        co.max_energy = float(obs.max_energy)
        if obs.active_goal is not None:
            co.has_goal = 1
            co.goal_x = int(obs.active_goal[0])
            co.goal_y = int(obs.active_goal[1])
        else:
            co.has_goal = 0
            co.goal_x = 0
            co.goal_y = 0
        co.has_key = 1 if obs.has_key else 0
        co.goal_reached = 1 if obs.goal_reached else 0
        co.last_action_event = _EVENT_MAP.get(obs.last_action_event, 0)
        co.last_damage = float(obs.last_damage)
        co.visible_cell_count = n_cells
        co.visible_cells = self._cell_buf if n_cells > 0 else None

        if use_cached_fast:
            self._lib.sentience_brain_step_cached_fast(self._handle, ctypes.byref(co), ctypes.byref(self._cmd_c))
        else:
            self._lib.sentience_brain_step(self._handle, ctypes.byref(co), ctypes.byref(self._cmd_c))

        out = self._cmd_c
        act = _ACTION_LIST[out.action] if out.action < len(_ACTION_LIST) else ActionType.WAIT
        algo = _ALGO_NAMES[out.algorithm_used] if out.algorithm_used < len(_ALGO_NAMES) else "A*"
        return NPCCommand(
            action=act,
            target=(int(out.target_x), int(out.target_y)) if out.has_target else None,
            intent_reason=algo.lower(),
            confidence=float(out.confidence),
            stress=float(out.stress),
            is_escaping_stuck=bool(out.is_escaping_stuck),
            algorithm_used=algo,
            nodes_expanded=int(out.nodes_expanded),
            tick_time_ms=float(out.tick_time_ms),
            subgoal="native",
            info_loss=bool(out.info_loss),
        )

    def get_stats(self) -> SentienceBrainStats:
        stats = SentienceBrainStats()
        self._lib.sentience_brain_get_stats(self._handle, ctypes.byref(stats))
        return stats

    def get_source_trust(self, source_name: str) -> float:
        sid = self._source_ids.get(source_name, -1)
        if sid < 0:
            return 0.35
        return float(self._lib.sentience_brain_get_source_trust(self._handle, sid))


class NativeBatchRunner:
    """Zero-overhead C++ batch & time-sliced runner for 1,000+ concurrent NPCs."""

    def __init__(
        self,
        count: int,
        seed_base: int = 0,
        max_energy: float = 100.0,
        budget: Optional[BudgetConfig] = None,
        lite_mode: bool = False,
        cells_per_npc: int = 25,
    ) -> None:
        self._lib = _get_lib()
        self.count = int(count)
        self.cells_per_npc = int(cells_per_npc)
        cfg = _to_c_config(budget, lite_mode=lite_mode)

        self.handles = (ctypes.c_void_p * self.count)()
        self.observations = (SentienceObservationInput * self.count)()
        self.commands = (SentienceCommandOutput * self.count)()
        self.cell_pool = (SentienceCellInput * (self.count * self.cells_per_npc))()
        self.cursor = ctypes.c_int32(0)

        for i in range(self.count):
            h = self._lib.sentience_brain_create(seed_base + i, float(max_energy), ctypes.byref(cfg))
            self.handles[i] = h
            base = i * self.cells_per_npc
            self.observations[i].visible_cells = ctypes.cast(
                ctypes.byref(self.cell_pool, base * ctypes.sizeof(SentienceCellInput)),
                ctypes.POINTER(SentienceCellInput),
            )
            self.observations[i].visible_cell_count = self.cells_per_npc
            self.observations[i].max_energy = float(max_energy)
            self.observations[i].energy = float(max_energy)

    def __del__(self) -> None:
        lib = getattr(self, "_lib", None)
        handles = getattr(self, "handles", None)
        if lib is not None and handles is not None:
            for i in range(len(handles)):
                if handles[i]:
                    lib.sentience_brain_destroy(handles[i])
                    handles[i] = None

    def step_all(self, use_cached_fast: bool = False) -> None:
        self._lib.sentience_brain_step_batch(
            self.handles,
            self.observations,
            self.commands,
            self.count,
            1 if use_cached_fast else 0,
        )

    def step_sliced(self, max_budget_us: float = 2000.0, use_cached_fast: bool = False) -> int:
        return int(
            self._lib.sentience_brain_step_batch_sliced(
                self.handles,
                self.observations,
                self.commands,
                self.count,
                ctypes.byref(self.cursor),
                float(max_budget_us),
                1 if use_cached_fast else 0,
            )
        )
