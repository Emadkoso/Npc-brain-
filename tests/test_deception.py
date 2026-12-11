from sentience.beliefs import BeliefStore
from sentience.types import BudgetConfig, CellPerception, SignClaim, TileType


def test_liar_sign_detected_and_trust_drops():
    store = BeliefStore(BudgetConfig())
    sign = CellPerception(
        x=1,
        y=1,
        tile_type=TileType.SIGN.value,
        sign_claim=SignClaim(kind="goal", x=4, y=4),
        sign_source="liar_bob",
    )
    store.update_from_observation(step=0, visible_cells=[sign])
    initial_trust = store.get_source_trust("liar_bob").trust_score
    assert initial_trust == 0.35

    # Now NPC observes (4, 4) directly and sees it's a WALL / HAZARD, not a GOAL
    store.update_from_observation(
        step=3,
        visible_cells=[CellPerception(x=4, y=4, tile_type=TileType.HAZARD.value, hazard_damage=5.0)],
    )
    trust = store.get_source_trust("liar_bob")
    assert trust.claims_contradicted == 1
    assert trust.trust_score < initial_trust
    assert store.deceptions_detected >= 1


def test_honest_sign_increases_trust_and_persists_across_steps():
    store = BeliefStore(BudgetConfig())
    sign = CellPerception(
        x=1,
        y=1,
        tile_type=TileType.SIGN.value,
        sign_claim=SignClaim(kind="goal", x=6, y=6),
        sign_source="honest_alice",
    )
    store.update_from_observation(step=0, visible_cells=[sign])
    store.update_from_observation(step=5, visible_cells=[CellPerception(x=6, y=6, tile_type=TileType.GOAL.value)])
    trust = store.get_source_trust("honest_alice")
    assert trust.claims_supported == 1
    assert trust.trust_score > 0.35
    # Verify liar trust stays low if contradicted
    store.update_from_observation(
        step=6,
        visible_cells=[
            CellPerception(
                x=2,
                y=2,
                tile_type=TileType.SIGN.value,
                sign_claim=SignClaim(kind="safe", x=7, y=7),
                sign_source="liar_bob",
            )
        ],
    )
    store.update_from_observation(step=7, visible_cells=[CellPerception(x=7, y=7, tile_type=TileType.WALL.value)])
    assert store.get_source_trust("liar_bob").trust_score < 0.25
