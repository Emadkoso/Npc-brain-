"""Example 06: Memory and belief debugging snapshot."""

from __future__ import annotations

import json

from sentience import NPCBrain
from sentience.types import BudgetConfig, CellPerception, SignClaim, TileType, WorldObservation

brain = NPCBrain(seed=0, budget=BudgetConfig(max_tick_history=100, claim_max_age_steps=50))
brain.step(
    WorldObservation(
        step=0,
        position=(2, 2),
        energy=85.0,
        max_energy=100.0,
        visible_cells=[
            CellPerception(x=2, y=2, tile_type=TileType.EMPTY.value),
            CellPerception(
                x=3,
                y=2,
                tile_type=TileType.SIGN.value,
                sign_claim=SignClaim(kind="goal", x=9, y=9),
                sign_source="watchtower",
            ),
        ],
        active_goal=(9, 9),
    )
)
print(json.dumps(brain.get_debug_snapshot(), indent=2))
