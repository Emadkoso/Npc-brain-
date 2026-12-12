// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using System.Collections.Generic;
using UnityEngine;
using Sentience.CognitiveAI;

namespace Sentience.Demo
{
    public class DemoNpcState
    {
        public string Id;
        public NPCBrain Brain;
        public Coord Position;
        public float Energy;
        public bool HasKey;
        public bool GoalReached;
        public string LastEvent = "none";
        public float LastDamage;
        public NPCCommand LastCommand;
        public readonly List<string> DecisionHistory = new List<string>();
        public GameObject VisualObject;
    }

    /// <summary>
    /// Runnable Unity demonstration driving 3 autonomous NPCs with independent SENTIENCE brains
    /// inside a dynamic 15x15 world with hidden walls, a lying sign, an energy cache, and a dynamic gate.
    /// </summary>
    public class SentienceDemoController : MonoBehaviour
    {
        [Header("Simulation Settings")]
        public float TickIntervalSeconds = 0.25f;
        public int VisionRadius = 3;
        public int DynamicGateFlipStep = 12;

        public readonly List<DemoNpcState> Npcs = new List<DemoNpcState>();
        public int CurrentStep { get; private set; }
        public bool GateOpen { get; private set; } = true;

        private readonly Dictionary<Coord, TileType> _world = new Dictionary<Coord, TileType>();
        private readonly Coord _goalCoord = new Coord(13, 13);
        private float _timer;

        private void Start()
        {
            BuildWorld();
            SpawnNpcs();
        }

        private void Update()
        {
            _timer += Time.deltaTime;
            if (_timer >= TickIntervalSeconds)
            {
                _timer = 0f;
                StepSimulation();
            }
        }

        public void BuildWorld()
        {
            _world.Clear();
            for (int x = 0; x < 15; x++)
            {
                for (int y = 0; y < 15; y++)
                {
                    bool border = x == 0 || y == 0 || x == 14 || y == 14;
                    _world[new Coord(x, y)] = border ? TileType.Wall : TileType.Empty;
                }
            }

            // Central dividing wall with a dynamic gate at (7, 7) and detour at (7, 12)
            for (int y = 1; y < 12; y++)
                _world[new Coord(7, y)] = TileType.Wall;
            _world[new Coord(7, 7)] = TileType.Gate;
            _world[new Coord(4, 5)] = TileType.Cache;
            _world[new Coord(3, 10)] = TileType.Key;
            _world[new Coord(7, 12)] = TileType.Door;
            _world[_goalCoord] = TileType.Goal;
        }

        private void SpawnNpcs()
        {
            Npcs.Clear();
            var starts = new (string id, Coord pos, Color color)[]
            {
                ("Guard_Alpha", new Coord(2, 2), Color.cyan),
                ("Scout_Beta", new Coord(2, 7), Color.green),
                ("Runner_Gamma", new Coord(2, 12), Color.yellow)
            };

            for (int i = 0; i < starts.Length; i++)
            {
                var (id, pos, color) = starts[i];
                var go = GameObject.CreatePrimitive(PrimitiveType.Capsule);
                go.name = id;
                go.transform.position = new Vector3(pos.X, 0.5f, pos.Y);
                var renderer = go.GetComponent<Renderer>();
                if (renderer != null) renderer.material.color = color;

                Npcs.Add(new DemoNpcState
                {
                    Id = id,
                    Brain = new NPCBrain(seed: i + 1, maxEnergy: 120f),
                    Position = pos,
                    Energy = 120f,
                    VisualObject = go
                });
            }
        }

        public void StepSimulation()
        {
            if (CurrentStep == DynamicGateFlipStep)
                GateOpen = false; // Dynamic world change forces NPCs to revise plans

            foreach (var npc in Npcs)
            {
                if (npc.GoalReached || npc.Energy <= 0f)
                    continue;

                var obs = BuildObservation(npc);
                var cmd = npc.Brain.Step(obs);
                npc.LastCommand = cmd;
                npc.DecisionHistory.Add($"t={CurrentStep}: {cmd.Action} ({cmd.AlgorithmUsed}) -> {cmd.Subgoal}");
                if (npc.DecisionHistory.Count > 8)
                    npc.DecisionHistory.RemoveAt(0);

                ApplyAction(npc, cmd);
                if (npc.VisualObject != null)
                    npc.VisualObject.transform.position = new Vector3(npc.Position.X, 0.5f, npc.Position.Y);
            }

            CurrentStep++;
        }

        private WorldObservation BuildObservation(DemoNpcState npc)
        {
            var visible = new List<CellPerception>();
            for (int dx = -VisionRadius; dx <= VisionRadius; dx++)
            {
                for (int dy = -VisionRadius; dy <= VisionRadius; dy++)
                {
                    var c = new Coord(npc.Position.X + dx, npc.Position.Y + dy);
                    if (!_world.TryGetValue(c, out var tile))
                        continue;

                    var cp = new CellPerception
                    {
                        X = c.X,
                        Y = c.Y,
                        TileType = tile,
                        GateOpen = tile == TileType.Gate ? (bool?)GateOpen : null
                    };

                    // Place a deceptive sign at (3, 2) and an honest sign at (3, 6)
                    if (c.X == 3 && c.Y == 2)
                    {
                        cp.TileType = TileType.Sign;
                        cp.SignSource = "lying_poster";
                        cp.SignClaim = new SignClaim { Kind = "goal", X = 1, Y = 13 };
                    }
                    else if (c.X == 3 && c.Y == 6)
                    {
                        cp.TileType = TileType.Sign;
                        cp.SignSource = "honest_radio";
                        cp.SignClaim = new SignClaim { Kind = "goal", X = _goalCoord.X, Y = _goalCoord.Y };
                    }

                    visible.Add(cp);
                }
            }

            return new WorldObservation
            {
                Step = CurrentStep,
                Position = npc.Position,
                Energy = npc.Energy,
                MaxEnergy = 120f,
                VisibleCells = visible,
                LastActionEvent = npc.LastEvent,
                LastDamage = npc.LastDamage,
                ActiveGoal = null,
                HasKey = npc.HasKey,
                GoalReached = npc.GoalReached,
                ScenarioName = "unity_demo"
            };
        }

        private void ApplyAction(DemoNpcState npc, NPCCommand cmd)
        {
            npc.LastDamage = 0f;
            npc.Energy = Mathf.Max(0f, npc.Energy - 1f);

            if (cmd.Action == ActionType.Interact)
            {
                var tile = _world[npc.Position];
                if (tile == TileType.Key)
                {
                    npc.HasKey = true;
                    npc.LastEvent = "picked_key";
                    _world[npc.Position] = TileType.Empty;
                }
                else if (tile == TileType.Cache)
                {
                    npc.Energy = Mathf.Min(120f, npc.Energy + 40f);
                    npc.LastEvent = "collected_cache";
                    _world[npc.Position] = TileType.Empty;
                }
                else
                {
                    npc.LastEvent = "none";
                }
                return;
            }

            if (cmd.Action == ActionType.Wait)
            {
                npc.LastEvent = "none";
                return;
            }

            var target = cmd.Target ?? npc.Position;
            if (!_world.TryGetValue(target, out var targetTile) ||
                targetTile == TileType.Wall ||
                (targetTile == TileType.Gate && !GateOpen) ||
                (targetTile == TileType.Door && !npc.HasKey))
            {
                npc.LastEvent = "blocked";
                return;
            }

            npc.Position = target;
            if (targetTile == TileType.Door && npc.HasKey)
            {
                _world[target] = TileType.Empty;
                npc.LastEvent = "unlocked_door";
            }
            else if (target == _goalCoord)
            {
                npc.GoalReached = true;
                npc.LastEvent = "goal_reached";
            }
            else
            {
                npc.LastEvent = "moved";
            }
        }
    }
}
