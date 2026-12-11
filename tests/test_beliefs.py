from sentience.beliefs import BeliefStore
from sentience.types import BudgetConfig, CellPerception, SignClaim, SourceType, TileType


def test_direct_observation_sets_confidence_1():
    store = BeliefStore(BudgetConfig())
    cells = [CellPerception(x=1, y=1, tile_type=TileType.EMPTY.value)]
    store.update_from_observation(step=0, visible_cells=cells)
    b = store.get((1, 1))
    assert b is not None
    assert b.confidence == 1.0
    assert b.source_type == SourceType.DIRECT.value
    assert b.first_seen_step == 0
    assert b.last_seen_step == 0


def test_sign_claim_does_not_overwrite_direct_belief_before_verification():
    store = BeliefStore(BudgetConfig())
    sign = CellPerception(
        x=0,
        y=0,
        tile_type=TileType.SIGN.value,
        sign_claim=SignClaim(kind="goal", x=5, y=5),
        sign_source="stranger_1",
    )
    store.update_from_observation(step=1, visible_cells=[sign])

    trust = store.get_source_trust("stranger_1")
    assert abs(trust.trust_score - 0.35) < 1e-6
    assert trust.claims_made == 1

    claimed = store.get((5, 5))
    assert claimed is None or claimed.source_type != SourceType.DIRECT.value
    assert store.has_pending_claim((5, 5))


def test_budget_limits_belief_updates_per_tick():
    cfg = BudgetConfig(max_belief_updates_per_tick=5, max_belief_size=100)
    store = BeliefStore(cfg)
    cells = [CellPerception(x=i, y=0, tile_type=TileType.EMPTY.value) for i in range(15)]
    stats = store.update_from_observation(step=0, visible_cells=cells)
    assert stats["updates_applied"] <= 5
    assert len(store.cells) <= 5


def test_memory_pressure_consolidation_prunes_unrelated_oldest():
    cfg = BudgetConfig(max_belief_size=10, max_belief_updates_per_tick=50)
    store = BeliefStore(cfg)
    for step in range(10):
        store.update_from_observation(
            step=step,
            visible_cells=[CellPerception(x=step, y=0, tile_type=TileType.EMPTY.value)],
        )
    assert len(store.cells) == 10
    pruned = store.consolidate(goal=(9, 0), keep_ratio=0.6)
    assert pruned > 0
    assert len(store.cells) <= 6
    assert (9, 0) in store.cells


def test_boundary_change_triggers_cache_invalidation():
    store = BeliefStore(BudgetConfig())
    store.update_from_observation(0, [CellPerception(x=2, y=2, tile_type=TileType.EMPTY.value)])
    assert store.boundary_changed is False

    # Same tile again -> no boundary change
    store.update_from_observation(1, [CellPerception(x=2, y=2, tile_type=TileType.EMPTY.value)])
    assert store.boundary_changed is False

    # Wall appears -> boundary change!
    store.update_from_observation(2, [CellPerception(x=2, y=2, tile_type=TileType.WALL.value)])
    assert store.boundary_changed is True
    store.acknowledge_boundary_change()
    assert store.boundary_changed is False

    # Newly discovered hazards and overlays change route costs too.
    store.update_from_observation(
        3,
        [CellPerception(x=3, y=2, tile_type=TileType.HAZARD.value, hazard_damage=45.0)],
    )
    assert store.boundary_changed is True
