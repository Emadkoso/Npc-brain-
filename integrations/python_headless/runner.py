"""Headless Python runner for SENTIENCE SDK."""

from __future__ import annotations

import json
import sys
from typing import Dict

from sentience.brain import NPCBrain
from sentience.registry import ToolRegistry
from sentience.types import CellPerception, SignClaim, WorldObservation


def run_headless_stdin() -> None:
    """Reads JSON observation lines from stdin and writes JSON NPCCommand lines to stdout."""
    brain = NPCBrain(seed=0, max_energy=100.0)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        data: Dict = json.loads(line)
        cells = [
            CellPerception(
                x=c["x"],
                y=c["y"],
                tile_type=c.get("tile_type", "empty"),
                overlay=c.get("overlay"),
                sign_claim=SignClaim(**c["sign_claim"]) if c.get("sign_claim") else None,
                sign_source=c.get("sign_source"),
                hazard_damage=c.get("hazard_damage"),
                relay_active=c.get("relay_active"),
                gate_open=c.get("gate_open"),
            )
            for c in data.get("visible_cells", [])
        ]
        obs = WorldObservation(
            step=data["step"],
            position=tuple(data["position"]),
            energy=data["energy"],
            max_energy=data.get("max_energy", 100.0),
            visible_cells=cells,
            last_action_event=data.get("last_action_event", "none"),
            last_damage=data.get("last_damage", 0.0),
            active_goal=tuple(data["active_goal"]) if data.get("active_goal") else None,
            has_key=data.get("has_key", False),
            goal_reached=data.get("goal_reached", False),
        )
        cmd = brain.step(obs)
        print(
            json.dumps(
                {
                    "action": cmd.action.value,
                    "target": list(cmd.target) if cmd.target else None,
                    "intent_reason": cmd.intent_reason,
                    "confidence": cmd.confidence,
                    "stress": cmd.stress,
                    "is_escaping_stuck": cmd.is_escaping_stuck,
                    "algorithm_used": cmd.algorithm_used,
                }
            ),
            flush=True,
        )


if __name__ == "__main__":
    if "--check" in sys.argv:
        print(json.dumps(ToolRegistry.inspect_environment(), indent=2))
    else:
        run_headless_stdin()
