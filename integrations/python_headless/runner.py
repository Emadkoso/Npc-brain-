"""Headless Python JSON-lines bridge for SENTIENCE SDK.

Input JSON Contract (one JSON object per line on stdin):
  Step command (default):
    {
      "npc_id": "guard_1",              # optional, default "default" (multi-NPC isolation)
      "step": 0,                        # required int
      "position": [1, 1],               # required [x, y]
      "energy": 100.0,                  # required float
      "max_energy": 100.0,              # optional float, default 100.0
      "visible_cells": [                # optional list of cell dicts
        {"x": 1, "y": 1, "tile_type": "empty", "overlay": null, "sign_claim": null, "sign_source": null}
      ],
      "last_action_event": "none",      # optional str
      "last_damage": 0.0,               # optional float
      "active_goal": [10, 10],          # optional [x, y] or null
      "has_key": false,                 # optional bool
      "goal_reached": false,            # optional bool
      "seed": 0                         # optional int (used when creating a new npc_id)
    }

  Control commands:
    {"command": "reset", "npc_id": "guard_1", "max_energy": 100.0, "preserve_sources": true}
    {"command": "stats", "npc_id": "guard_1"}

Output JSON Contract (one JSON object per line on stdout):
  On success (step):
    {"status": "ok", "npc_id": "...", "action": "...", "target": [x, y], "intent_reason": "...",
     "confidence": 0.7, "stress": 0.0, "is_escaping_stuck": false, "algorithm_used": "A*",
     "nodes_expanded": 12, "tick_time_ms": 0.15, "subgoal": "goal"}
  On error:
    {"status": "error", "error_type": "...", "error": "..."}
"""

from __future__ import annotations

import json
import sys
from typing import Any, Dict

from sentience.brain import NPCBrain
from sentience.registry import ToolRegistry
from sentience.types import CellPerception, SignClaim, WorldObservation


def _error_response(error_type: str, message: str) -> str:
    return json.dumps({"status": "error", "error_type": error_type, "error": message})


def process_json_line(line: str, brains: Dict[str, NPCBrain]) -> str:
    """Process a single JSON command/observation line and return a JSON response string."""
    try:
        data: Any = json.loads(line)
    except json.JSONDecodeError as exc:
        return _error_response("JSONDecodeError", f"Invalid JSON: {exc}")

    if not isinstance(data, dict):
        return _error_response("ValidationError", "Input JSON must be an object.")

    npc_id = str(data.get("npc_id", "default"))
    command = data.get("command")

    if command == "reset":
        brain = brains.get(npc_id)
        if brain is None:
            brain = NPCBrain(seed=int(data.get("seed", 0)), max_energy=float(data.get("max_energy", 100.0)))
            brains[npc_id] = brain
        else:
            brain.reset_episode(
                max_energy=float(data.get("max_energy", 100.0)),
                preserve_sources=data.get("preserve_sources"),
            )
        return json.dumps({"status": "ok", "command": "reset", "npc_id": npc_id})

    if command == "stats":
        brain = brains.get(npc_id)
        if brain is None:
            return _error_response("NotFoundError", f"Unknown npc_id '{npc_id}'.")
        return json.dumps(
            {
                "status": "ok",
                "command": "stats",
                "npc_id": npc_id,
                "total_ticks": brain.total_ticks,
                "memory_footprint_kb": brain.memory_footprint_kb(),
                "self_model": brain.self_model.summary(),
            }
        )

    try:
        step = int(data["step"])
        pos_raw = data["position"]
        if not isinstance(pos_raw, (list, tuple)) or len(pos_raw) != 2:
            raise ValueError("'position' must be a 2-element [x, y] list.")
        position = (int(pos_raw[0]), int(pos_raw[1]))
        energy = float(data["energy"])
    except KeyError as exc:
        return _error_response("MissingFieldError", f"Missing required field: {exc}")
    except (TypeError, ValueError) as exc:
        return _error_response("ValidationError", f"Invalid field value: {exc}")

    max_energy = float(data.get("max_energy", 100.0))
    brain = brains.get(npc_id)
    if brain is None:
        brain = NPCBrain(seed=int(data.get("seed", 0)), max_energy=max_energy)
        brains[npc_id] = brain

    try:
        cells = []
        for c in data.get("visible_cells", []):
            sc_raw = c.get("sign_claim")
            sc = SignClaim(kind=str(sc_raw["kind"]), x=int(sc_raw["x"]), y=int(sc_raw["y"])) if sc_raw else None
            cells.append(
                CellPerception(
                    x=int(c["x"]),
                    y=int(c["y"]),
                    tile_type=str(c.get("tile_type", "empty")),
                    overlay=c.get("overlay"),
                    sign_claim=sc,
                    sign_source=c.get("sign_source"),
                    hazard_damage=float(c["hazard_damage"]) if c.get("hazard_damage") is not None else None,
                    relay_active=c.get("relay_active"),
                    gate_open=c.get("gate_open"),
                )
            )
        goal_raw = data.get("active_goal")
        active_goal = (int(goal_raw[0]), int(goal_raw[1])) if goal_raw else None

        obs = WorldObservation(
            step=step,
            position=position,
            energy=energy,
            max_energy=max_energy,
            visible_cells=cells,
            last_action_event=str(data.get("last_action_event", "none")),
            last_damage=float(data.get("last_damage", 0.0)),
            active_goal=active_goal,
            has_key=bool(data.get("has_key", False)),
            goal_reached=bool(data.get("goal_reached", False)),
        )
    except (KeyError, TypeError, ValueError) as exc:
        return _error_response("ValidationError", f"Invalid cell or observation payload: {exc}")

    cmd = brain.step(obs)
    return json.dumps(
        {
            "status": "ok",
            "npc_id": npc_id,
            "action": cmd.action.value,
            "target": list(cmd.target) if cmd.target else None,
            "intent_reason": cmd.intent_reason,
            "confidence": cmd.confidence,
            "stress": cmd.stress,
            "is_escaping_stuck": cmd.is_escaping_stuck,
            "algorithm_used": cmd.algorithm_used,
            "nodes_expanded": cmd.nodes_expanded,
            "tick_time_ms": cmd.tick_time_ms,
            "subgoal": cmd.subgoal,
        }
    )


def run_headless_stdin() -> None:
    """Reads JSON observation lines from stdin and writes JSON NPCCommand lines to stdout."""
    brains: Dict[str, NPCBrain] = {}
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        print(process_json_line(line, brains), flush=True)


if __name__ == "__main__":
    if "--check" in sys.argv:
        print(json.dumps(ToolRegistry.inspect_environment(), indent=2))
    else:
        run_headless_stdin()
