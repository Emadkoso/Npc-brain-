"""Belief store and deception/evidence tracker for SENTIENCE."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from sentience.types import (
    BeliefCell,
    BudgetConfig,
    CellPerception,
    Coord,
    SignClaim,
    SourceTrust,
    SourceType,
    TileType,
)


@dataclass
class PendingClaim:
    coord: Coord
    claimed_kind: str
    source_id: str
    step_received: int


class EvidenceTracker:
    """Tracks sign sources, trust scores, and verifies claims against direct observations."""

    DEFAULT_TRUST = 0.35

    def __init__(self) -> None:
        self.sources: Dict[str, SourceTrust] = {}
        self.pending_claims: Dict[Coord, List[PendingClaim]] = {}
        self.deceptions_detected: int = 0
        self.deceptions_encountered: int = 0
        self.false_trust_events: int = 0

    def get_source(self, source_id: str) -> SourceTrust:
        if source_id not in self.sources:
            self.sources[source_id] = SourceTrust(
                source_id=source_id,
                trust_score=self.DEFAULT_TRUST,
            )
        return self.sources[source_id]

    def register_claim(self, claim: SignClaim, source_id: str, step: int) -> None:
        src = self.get_source(source_id)
        src.claims_made += 1
        coord = (claim.x, claim.y)
        self.pending_claims.setdefault(coord, []).append(
            PendingClaim(
                coord=coord,
                claimed_kind=claim.kind,
                source_id=source_id,
                step_received=step,
            )
        )

    def contradict_source(self, source_id: str) -> None:
        src = self.get_source(source_id)
        src.claims_contradicted += 1
        # Sharp trust decay on contradiction, never forgotten
        src.trust_score = max(0.02, src.trust_score * 0.4 - 0.05)
        self.deceptions_detected += 1

    def support_source(self, source_id: str) -> None:
        src = self.get_source(source_id)
        src.claims_supported += 1
        src.trust_score = min(0.98, src.trust_score + 0.15 * (1.0 - src.trust_score))

    def verify_against_observation(self, cell: CellPerception) -> List[Tuple[str, bool]]:
        """Check any pending claims at (cell.x, cell.y) against direct observation.

        Returns list of (source_id, is_supported).
        """
        coord = (cell.x, cell.y)
        claims = self.pending_claims.pop(coord, [])
        results: List[Tuple[str, bool]] = []
        for pc in claims:
            supported = self._claim_matches_cell(pc.claimed_kind, cell)
            if supported:
                self.support_source(pc.source_id)
            else:
                self.deceptions_encountered += 1
                self.contradict_source(pc.source_id)
            results.append((pc.source_id, supported))
        return results

    @staticmethod
    def _claim_matches_cell(claimed_kind: str, cell: CellPerception) -> bool:
        k = claimed_kind.lower()
        t = cell.tile_type.lower()
        if k == "safe":
            return t in (TileType.EMPTY.value, TileType.GOAL.value, TileType.KEY.value, TileType.CACHE.value) and cell.overlay is None
        return k == t


class BeliefStore:
    """Partial-observability belief map with bounded updates and memory consolidation."""

    PASSABLE_TILES = {
        TileType.EMPTY.value,
        TileType.GOAL.value,
        TileType.KEY.value,
        TileType.CACHE.value,
        TileType.SIGN.value,
        TileType.HAZARD.value,
        TileType.RELAY.value,
    }

    def __init__(self, budget: Optional[BudgetConfig] = None) -> None:
        self.budget = budget or BudgetConfig()
        self.cells: Dict[Coord, BeliefCell] = {}
        self.evidence = EvidenceTracker()
        self.boundary_changed: bool = False
        self.contradictions_detected: int = 0
        self.total_updates_applied: int = 0
        self.total_updates_dropped_by_budget: int = 0

    @property
    def deceptions_detected(self) -> int:
        return self.evidence.deceptions_detected

    def get(self, coord: Coord) -> Optional[BeliefCell]:
        return self.cells.get(coord)

    def get_source_trust(self, source_id: str) -> SourceTrust:
        return self.evidence.get_source(source_id)

    def has_pending_claim(self, coord: Coord) -> bool:
        return coord in self.evidence.pending_claims and len(self.evidence.pending_claims[coord]) > 0

    def acknowledge_boundary_change(self) -> None:
        self.boundary_changed = False

    def is_passable(self, coord: Coord, has_key: bool = False) -> bool:
        cell = self.cells.get(coord)
        if cell is None:
            return True  # Unknown cells are optimistically passable for frontier exploration
        if cell.tile_type == TileType.WALL.value or cell.tile_type == TileType.PIT.value:
            return False
        if cell.tile_type == TileType.DOOR.value:
            return has_key
        if cell.tile_type == TileType.GATE.value:
            return bool(cell.gate_open) if cell.gate_open is not None else False
        return True

    def lower_confidence(self, coord: Coord, factor: float = 0.5) -> None:
        if coord in self.cells:
            self.cells[coord].confidence = max(0.05, self.cells[coord].confidence * factor)

    def update_from_observation(self, step: int, visible_cells: List[CellPerception]) -> Dict[str, int]:
        max_updates = len(visible_cells) if self.budget.unbounded else self.budget.max_belief_updates_per_tick
        updates_applied = 0
        contradictions = 0

        for cp in visible_cells:
            if updates_applied >= max_updates:
                self.total_updates_dropped_by_budget += len(visible_cells) - updates_applied
                break

            coord = (cp.x, cp.y)
            # Verify any pending sign claims for this cell
            self.evidence.verify_against_observation(cp)

            # Register new sign claim if present (NEVER overwrite direct belief of target)
            if cp.sign_claim is not None and cp.sign_source:
                self.evidence.register_claim(cp.sign_claim, cp.sign_source, step)

            prev = self.cells.get(coord)
            if prev is None:
                self.cells[coord] = BeliefCell(
                    coord=coord,
                    tile_type=cp.tile_type,
                    overlay=cp.overlay,
                    sign_claim=cp.sign_claim,
                    sign_source=cp.sign_source,
                    first_seen_step=step,
                    last_seen_step=step,
                    confidence=1.0,
                    source_type=SourceType.DIRECT.value,
                    observed_damage=cp.hazard_damage or 0.0,
                    gate_open=cp.gate_open,
                    relay_active=cp.relay_active,
                )
                if cp.tile_type in (TileType.WALL.value, TileType.GATE.value, TileType.DOOR.value) or cp.overlay == "trap":
                    self.boundary_changed = True
            else:
                # Check for boundary / rule changes or belief contradictions
                if prev.tile_type != cp.tile_type or prev.gate_open != cp.gate_open or prev.overlay != cp.overlay:
                    self.boundary_changed = True
                    if prev.tile_type in self.PASSABLE_TILES and cp.tile_type in (TileType.WALL.value, TileType.PIT.value):
                        contradictions += 1
                        self.contradictions_detected += 1

                prev.tile_type = cp.tile_type
                prev.overlay = cp.overlay
                if cp.sign_claim is not None:
                    prev.sign_claim = cp.sign_claim
                if cp.sign_source is not None:
                    prev.sign_source = cp.sign_source
                prev.last_seen_step = step
                prev.confidence = 1.0 if contradictions == 0 else 0.7
                prev.source_type = SourceType.DIRECT.value
                if cp.hazard_damage is not None:
                    prev.observed_damage = max(prev.observed_damage, cp.hazard_damage)
                prev.gate_open = cp.gate_open
                prev.relay_active = cp.relay_active

            updates_applied += 1
            self.total_updates_applied += 1

        # Enforce max_belief_size cap
        if not self.budget.unbounded and len(self.cells) > self.budget.max_belief_size:
            self.consolidate(goal=None, keep_ratio=0.9)

        return {"updates_applied": updates_applied, "contradictions": contradictions}

    def consolidate(self, goal: Optional[Coord], keep_ratio: float = 0.75) -> int:
        """Prune oldest beliefs unrelated to the current goal when memory pressure is high."""
        if not self.cells:
            return 0
        target_len = max(1, int(len(self.cells) * keep_ratio))
        if len(self.cells) <= target_len:
            return 0

        # Score cells: keep goal, keys, doors, hazards, and recently seen cells
        def keep_priority(item: Tuple[Coord, BeliefCell]) -> Tuple[int, int]:
            c, b = item
            important = 1 if (
                c == goal
                or b.tile_type in (TileType.GOAL.value, TileType.KEY.value, TileType.DOOR.value, TileType.HAZARD.value, TileType.GATE.value, TileType.RELAY.value)
            ) else 0
            return (important, b.last_seen_step)

        sorted_items = sorted(self.cells.items(), key=keep_priority, reverse=True)
        kept = dict(sorted_items[:target_len])
        pruned = len(self.cells) - len(kept)
        self.cells = kept
        return pruned

    def memory_pressure(self) -> float:
        if self.budget.max_belief_size <= 0:
            return 0.0
        return min(1.0, len(self.cells) / float(self.budget.max_belief_size))

    def get_trusted_claims(self, min_trust: float = 0.45) -> List[PendingClaim]:
        trusted: List[PendingClaim] = []
        for claims in self.evidence.pending_claims.values():
            for pc in claims:
                if self.evidence.get_source(pc.source_id).trust_score >= min_trust:
                    trusted.append(pc)
        return trusted
