"""Example 05: Multi-NPC isolation, StaggeredScheduler, and JSON Save/Load."""

from __future__ import annotations

import json

from sentience import NPCBrain, StaggeredScheduler
from sentience.types import CellPerception, TileType, WorldObservation

sched = StaggeredScheduler(stagger_groups=2)
sched.register("guard_1", NPCBrain(seed=1, max_energy=100.0))
sched.register("scout_2", NPCBrain(seed=2, max_energy=100.0))

obs_map = {
    "guard_1": WorldObservation(
        step=0,
        position=(1, 1),
        energy=100.0,
        max_energy=100.0,
        visible_cells=[CellPerception(x=1, y=1, tile_type=TileType.EMPTY.value)],
        active_goal=(6, 6),
    ),
    "scout_2": WorldObservation(
        step=0,
        position=(8, 8),
        energy=90.0,
        max_energy=100.0,
        visible_cells=[CellPerception(x=8, y=8, tile_type=TileType.EMPTY.value)],
        active_goal=(2, 2),
    ),
}

cmds, stats = sched.step_all(obs_map, tick=0)
saved = json.dumps(sched.get("guard_1").to_dict())
restored = NPCBrain.from_dict(json.loads(saved))
print(
    f"MultiNPC OK: total={stats.total_npcs}, guard_1={cmds['guard_1'].action.value}, "
    f"scout_2={cmds['scout_2'].action.value}, restored_ticks={restored.total_ticks}"
)
