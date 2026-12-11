"""Belief store and deception/evidence tracker for SENTIENCE."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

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


_WALL_V = TileType.WALL.value
_PIT_V = TileType.PIT.value
_DOOR_V = TileType.DOOR.value
_GATE_V = TileType.GATE.value
_DIRECT_V = SourceType.DIRECT.value

@dataclass

class PendingClaim:
    coord: Coord
    claimed_kind: str
    source_id: str
    step_received: int


class EvidenceTracker:
    """Tracks sign sources, trust scores, claim aging, and verifies claims against direct observations."""

    DEFAULT_TRUST = 0.35

    def __init__(
        self,
        max_pending_claims: int = 500,
        claim_max_age_steps: int = 200,
        unbounded: bool = False,
    ) -> None:
        self.max_pending_claims = max_pending_claims
        self.claim_max_age_steps = claim_max_age_steps
        self.unbounded = unbounded
        self.sources: Dict[str, SourceTrust] = {}
        self.pending_claims: Dict[Coord, List[PendingClaim]] = {}
        self.deceptions_detected: int = 0
        self.deceptions_encountered: int = 0
        self.false_trust_events: int = 0
        self.stale_claims_expired: int = 0
        self._total_pending_count: int = 0

    def get_source(self, source_id: str) -> SourceTrust:
        trust = self.sources.get(source_id)
        if trust is None:
            trust = SourceTrust(source_id=source_id, trust_score=self.DEFAULT_TRUST)
            self.sources[source_id] = trust
        return trust

    def register_claim(self, claim: SignClaim, source_id: str, step: int) -> None:
        src = self.get_source(source_id)
        src.claims_made += 1
        coord = (claim.x, claim.y)
        claims = self.pending_claims.setdefault(coord, [])

        # Deduplicate identical pending claim from same source at same coord
        for existing in claims:
            if existing.source_id == source_id and existing.claimed_kind == claim.kind:
                existing.step_received = step
                return

        claims.append(
            PendingClaim(
                coord=coord,
                claimed_kind=claim.kind,
                source_id=source_id,
                step_received=step,
            )
        )
        self._total_pending_count += 1

        if not self.unbounded and self.max_pending_claims > 0 and self._total_pending_count > self.max_pending_claims:
            self._evict_oldest_claims(self._total_pending_count - self.max_pending_claims)

    def _evict_oldest_claims(self, count: int) -> None:
        if count <= 0:
            return
        all_items: List[Tuple[int, Coord, int]] = []
        for coord, clist in self.pending_claims.items():
            for idx, pc in enumerate(clist):
                all_items.append((pc.step_received, coord, idx))
        all_items.sort(key=lambda t: t[0])
        to_remove: Dict[Coord, Set[int]] = {}
        for _, coord, idx in all_items[:count]:
            to_remove.setdefault(coord, set()).add(idx)
        for coord, idx_set in to_remove.items():
            clist = self.pending_claims.get(coord, [])
            kept = [pc for i, pc in enumerate(clist) if i not in idx_set]
            removed = len(clist) - len(kept)
            self._total_pending_count = max(0, self._total_pending_count - removed)
            self.stale_claims_expired += removed
            if kept:
                self.pending_claims[coord] = kept
            else:
                self.pending_claims.pop(coord, None)

    def prune_stale_claims(self, current_step: int) -> int:
        """Expire pending claims older than claim_max_age_steps without penalizing sources."""
        if self.claim_max_age_steps <= 0 or not self.pending_claims:
            return 0
        expired = 0
        empty_coords: List[Coord] = []
        for coord, clist in self.pending_claims.items():
            kept = [pc for pc in clist if (current_step - pc.step_received) <= self.claim_max_age_steps]
            diff = len(clist) - len(kept)
            if diff > 0:
                expired += diff
                self._total_pending_count = max(0, self._total_pending_count - diff)
                if kept:
                    self.pending_claims[coord] = kept
                else:
                    empty_coords.append(coord)
        for c in empty_coords:
            del self.pending_claims[c]
        self.stale_claims_expired += expired
        return expired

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

    def verify_against_observation(
        self,
        cell: CellPerception,
        current_step: Optional[int] = None,
    ) -> List[Tuple[str, bool]]:
        """Check any pending claims at (cell.x, cell.y) against direct observation.

        Expired claims (older than claim_max_age_steps when current_step is provided)
        are retired as outdated without penalizing the source.
        Returns list of (source_id, is_supported) for non-expired claims.
        """
        coord = (cell.x, cell.y)
        claims = self.pending_claims.pop(coord, None)
        if not claims:
            return []
        self._total_pending_count = max(0, self._total_pending_count - len(claims))

        results: List[Tuple[str, bool]] = []
        for pc in claims:
            if (
                current_step is not None
                and self.claim_max_age_steps > 0
                and (current_step - pc.step_received) > self.claim_max_age_steps
            ):
                self.stale_claims_expired += 1
                continue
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

    _INDEXED_TYPES = (
        TileType.KEY.value,
        TileType.CACHE.value,
        TileType.GOAL.value,
        TileType.RELAY.value,
        TileType.HAZARD.value,
    )

    def __init__(self, budget: Optional[BudgetConfig] = None) -> None:
        self.budget = budget or BudgetConfig()
        self.cells: Dict[Coord, BeliefCell] = {}
        self.evidence = EvidenceTracker(
            max_pending_claims=self.budget.max_pending_claims,
            claim_max_age_steps=self.budget.claim_max_age_steps,
            unbounded=self.budget.unbounded,
        )
        self.boundary_changed: bool = False
        self.contradictions_detected: int = 0
        self.total_updates_applied: int = 0
        self.total_updates_dropped_by_budget: int = 0
        # O(1) subgoal index sets for fast lookup without scanning all cells
        self.special_coords: Dict[str, Set[Coord]] = {t: set() for t in self._INDEXED_TYPES}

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
        t = cell.tile_type
        if t == _WALL_V or t == _PIT_V:
            return False
        if t == _DOOR_V:
            return has_key
        if t == _GATE_V:
            return bool(cell.gate_open) if cell.gate_open is not None else False
        return True

    def lower_confidence(self, coord: Coord, factor: float = 0.5) -> None:
        cell = self.cells.get(coord)
        if cell is not None:
            cell.confidence = max(0.05, cell.confidence * factor)

    def _update_special_index(self, coord: Coord, old_type: Optional[str], new_type: str) -> None:
        if old_type == new_type:
            return
        if old_type in self.special_coords:
            self.special_coords[old_type].discard(coord)
        if new_type in self.special_coords:
            self.special_coords[new_type].add(coord)

    def update_from_observation(self, step: int, visible_cells: List[CellPerception]) -> Dict[str, int]:
        max_updates = len(visible_cells) if self.budget.unbounded else self.budget.max_belief_updates_per_tick
        updates_applied = 0
        map_contradictions = 0
        source_contradictions = 0

        stale_expired = self.evidence.prune_stale_claims(step)

        for cp in visible_cells:
            if updates_applied >= max_updates:
                self.total_updates_dropped_by_budget += len(visible_cells) - updates_applied
                break

            coord = (cp.x, cp.y)
            # Verify any pending sign claims for this cell
            if coord in self.evidence.pending_claims:
                ver_results = self.evidence.verify_against_observation(cp, current_step=step)
                for _, supported in ver_results:
                    if not supported:
                        source_contradictions += 1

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
                    source_type=_DIRECT_V,
                    observed_damage=cp.hazard_damage or 0.0,
                    gate_open=cp.gate_open,
                    relay_active=cp.relay_active,
                )
                self._update_special_index(coord, None, cp.tile_type)
                if (
                    cp.tile_type in (_WALL_V, _GATE_V, _DOOR_V, TileType.HAZARD.value)
                    or cp.overlay in ("crack", "fire", "trap")
                ):
                    self.boundary_changed = True
            else:
                # Per-cell contradiction tracking (prevents cross-cell confidence contamination)
                cell_contradiction = False
                if prev.tile_type != cp.tile_type or prev.gate_open != cp.gate_open or prev.overlay != cp.overlay:
                    self.boundary_changed = True
                    if prev.tile_type in self.PASSABLE_TILES and cp.tile_type in (_WALL_V, _PIT_V):
                        cell_contradiction = True
                        map_contradictions += 1
                        self.contradictions_detected += 1

                self._update_special_index(coord, prev.tile_type, cp.tile_type)
                prev.tile_type = cp.tile_type
                prev.overlay = cp.overlay
                if cp.sign_claim is not None:
                    prev.sign_claim = cp.sign_claim
                if cp.sign_source is not None:
                    prev.sign_source = cp.sign_source
                prev.last_seen_step = step
                if cell_contradiction:
                    prev.confidence = 0.7
                else:
                    prev.confidence = 1.0 if prev.confidence >= 0.99 else min(1.0, prev.confidence + 0.15)
                prev.source_type = _DIRECT_V
                if cp.hazard_damage is not None:
                    prev.observed_damage = max(prev.observed_damage, cp.hazard_damage)
                prev.gate_open = cp.gate_open
                prev.relay_active = cp.relay_active

            updates_applied += 1
            self.total_updates_applied += 1

        # Enforce max_belief_size cap
        if not self.budget.unbounded and len(self.cells) > self.budget.max_belief_size:
            target_ratio = min(0.9, self.budget.max_belief_size / float(len(self.cells)))
            self.consolidate(goal=None, keep_ratio=target_ratio)

        return {
            "updates_applied": updates_applied,
            "contradictions": map_contradictions,
            "source_contradictions": source_contradictions,
            "stale_claims_expired": stale_expired,
        }

    def consolidate(self, goal: Optional[Coord], keep_ratio: float = 0.75) -> int:
        """Prune oldest beliefs unrelated to the current goal when memory pressure is high."""
        if not self.cells:
            return 0
        target_len = max(1, int(len(self.cells) * keep_ratio))
        if len(self.cells) <= target_len:
            return 0

        important_types = (
            TileType.GOAL.value,
            TileType.KEY.value,
            TileType.DOOR.value,
            TileType.HAZARD.value,
            TileType.GATE.value,
            TileType.RELAY.value,
        )

        def keep_priority(item: Tuple[Coord, BeliefCell]) -> Tuple[int, int]:
            c, b = item
            important = 1 if (c == goal or b.tile_type in important_types) else 0
            return (important, b.last_seen_step)

        sorted_items = sorted(self.cells.items(), key=keep_priority, reverse=True)
        kept = dict(sorted_items[:target_len])
        pruned = len(self.cells) - len(kept)
        self.cells = kept

        # Rebuild special_coords index to match kept cells
        for s in self.special_coords.values():
            s.clear()
        for c, b in kept.items():
            if b.tile_type in self.special_coords:
                self.special_coords[b.tile_type].add(c)
        return pruned

    def memory_pressure(self) -> float:
        if self.budget.max_belief_size <= 0:
            return 0.0
        return min(1.0, len(self.cells) / float(self.budget.max_belief_size))

    def get_trusted_claims(self, min_trust: float = 0.45, current_step: Optional[int] = None) -> List[PendingClaim]:
        if current_step is not None:
            self.evidence.prune_stale_claims(current_step)
        trusted: List[PendingClaim] = []
        for claims in self.evidence.pending_claims.values():
            for pc in claims:
                if self.evidence.get_source(pc.source_id).trust_score >= min_trust:
                    trusted.append(pc)
        return trusted
