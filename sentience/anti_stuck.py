"""Anti-stuck monitor: stall/oscillation detection and escape interrupt."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, Optional

from sentience.types import Coord


@dataclass
class EscapeDirective:
    is_escaping: bool
    blacklisted_coord: Optional[Coord]
    ttl: int
    reason: str


class AntiStuckMonitor:
    """Detects stalls, A-B-A-B oscillations, and repeated blocks; manages cell blacklists."""

    def __init__(self, stall_threshold: int = 3, oscillation_window: int = 6) -> None:
        self.stall_threshold = stall_threshold
        self.oscillation_window = oscillation_window
        self.history: Deque[Coord] = deque(maxlen=max(stall_threshold, oscillation_window))
        self.blocked_streak: int = 0
        self.path_fail_streak: int = 0
        self.blacklist: Dict[Coord, int] = {}  # coord -> expiry_step
        self.stuck_events: int = 0
        self.escape_attempts: int = 0
        self.escape_successes: int = 0
        self._active_escape_start_pos: Optional[Coord] = None
        self._active_escape_step: Optional[int] = None

    def record_step(self, step: int, position: Coord, blocked: bool, path_failed: bool) -> None:
        self.history.append(position)
        self.blocked_streak = self.blocked_streak + 1 if blocked else 0
        self.path_fail_streak = self.path_fail_streak + 1 if path_failed else 0

        # Prune expired blacklist entries only if non-empty
        if self.blacklist:
            expired = [c for c, exp in self.blacklist.items() if step >= exp]
            for c in expired:
                del self.blacklist[c]

        # Check if previous escape succeeded (moved >= 2 Manhattan distance or progressed past stall)
        if self._active_escape_start_pos is not None and self._active_escape_step is not None:
            dist = abs(position[0] - self._active_escape_start_pos[0]) + abs(
                position[1] - self._active_escape_start_pos[1]
            )
            if dist >= 2:
                self.escape_successes += 1
                self._active_escape_start_pos = None
                self._active_escape_step = None
            elif step - self._active_escape_step > 6:
                self._active_escape_start_pos = None
                self._active_escape_step = None

    def is_stuck(self) -> bool:
        if self.blocked_streak >= 2 or self.path_fail_streak >= 2:
            return True
        n = len(self.history)
        if n >= self.stall_threshold:
            tail = list(self.history)[-self.stall_threshold :]
            if len(set(tail)) == 1:
                return True
        if n >= self.oscillation_window:
            window = list(self.history)[-self.oscillation_window :]
            if len(set(window)) <= 2:
                return True
        return False

    def trigger_escape(
        self,
        current_pos: Coord,
        failed_target: Optional[Coord],
        step: int,
        ttl: int = 5,
    ) -> EscapeDirective:
        self.stuck_events += 1
        self.escape_attempts += 1
        self._active_escape_start_pos = current_pos
        self._active_escape_step = step
        if failed_target is not None and failed_target != current_pos:
            self.blacklist[failed_target] = step + ttl
        return EscapeDirective(
            is_escaping=True,
            blacklisted_coord=failed_target,
            ttl=ttl,
            reason="stall_or_oscillation_detected",
        )

    def is_blacklisted(self, coord: Coord, step: int) -> bool:
        if not self.blacklist:
            return False
        exp = self.blacklist.get(coord)
        if exp is None:
            return False
        if step >= exp:
            del self.blacklist[coord]
            return False
        return True
