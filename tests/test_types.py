from sentience.types import (
    ActionType,
    BeliefCell,
    BudgetConfig,
    CellPerception,
    NPCCommand,
    SignClaim,
    SourceTrust,
    TileType,
    WorldObservation,
)


def test_source_trust_defaults():
    st = SourceTrust(source_id="npc_sign_1")
    assert st.trust_score == 0.35
    assert st.claims_made == 0
    assert st.claims_supported == 0
    assert st.claims_contradicted == 0


def test_budget_config_defaults():
    cfg = BudgetConfig()
    assert cfg.max_nodes_expanded_per_tick == 200
    assert cfg.max_belief_updates_per_tick == 50
    assert cfg.max_belief_size == 10000
    assert cfg.re_plan_interval == 5
    assert cfg.unbounded is False


def test_world_observation_and_command():
    obs = WorldObservation(
        step=1,
        position=(2, 3),
        energy=50.0,
        max_energy=100.0,
        visible_cells=[
            CellPerception(x=2, y=3, tile_type=TileType.EMPTY.value),
            CellPerception(
                x=3,
                y=3,
                tile_type=TileType.SIGN.value,
                sign_claim=SignClaim(kind="goal", x=10, y=10),
                sign_source="sign_A",
            ),
        ],
    )
    assert obs.position == (2, 3)
    assert len(obs.visible_cells) == 2

    cmd = NPCCommand(
        action=ActionType.MOVE_E,
        target=(3, 3),
        intent_reason="explore",
        confidence=0.8,
        stress=0.1,
        is_escaping_stuck=False,
    )
    assert cmd.action == ActionType.MOVE_E
    assert cmd.algorithm_used == "A*"
