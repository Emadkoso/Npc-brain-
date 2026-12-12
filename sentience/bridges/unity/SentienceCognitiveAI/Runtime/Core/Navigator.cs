// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using System;
using System.Collections.Generic;

namespace Sentience.CognitiveAI
{
    /// <summary>
    /// Fast binary min-heap priority queue for .NET Standard 2.1 (where System.Collections.Generic.PriorityQueue is unavailable).
    /// </summary>
    public sealed class FastPriorityQueue<T>
    {
        private struct HeapNode
        {
            public float Priority;
            public float Secondary;
            public int Sequence;
            public T Item;
        }

        private readonly List<HeapNode> _heap = new List<HeapNode>();
        private int _sequenceCounter;

        public int Count => _heap.Count;

        public void Enqueue(T item, float priority, float secondary = 0f)
        {
            _heap.Add(new HeapNode
            {
                Priority = priority,
                Secondary = secondary,
                Sequence = _sequenceCounter++,
                Item = item
            });
            SiftUp(_heap.Count - 1);
        }

        public T Dequeue(out float priority, out float secondary)
        {
            var root = _heap[0];
            priority = root.Priority;
            secondary = root.Secondary;

            int lastIdx = _heap.Count - 1;
            _heap[0] = _heap[lastIdx];
            _heap.RemoveAt(lastIdx);

            if (_heap.Count > 0)
                SiftDown(0);

            return root.Item;
        }

        private void SiftUp(int idx)
        {
            while (idx > 0)
            {
                int parent = (idx - 1) >> 1;
                if (Compare(_heap[idx], _heap[parent]) < 0)
                {
                    Swap(idx, parent);
                    idx = parent;
                }
                else break;
            }
        }

        private void SiftDown(int idx)
        {
            int count = _heap.Count;
            while (true)
            {
                int left = (idx << 1) + 1;
                int right = left + 1;
                int smallest = idx;

                if (left < count && Compare(_heap[left], _heap[smallest]) < 0)
                    smallest = left;
                if (right < count && Compare(_heap[right], _heap[smallest]) < 0)
                    smallest = right;

                if (smallest == idx) break;
                Swap(idx, smallest);
                idx = smallest;
            }
        }

        private static int Compare(in HeapNode a, in HeapNode b)
        {
            int cmp = a.Priority.CompareTo(b.Priority);
            if (cmp != 0) return cmp;
            cmp = a.Secondary.CompareTo(b.Secondary);
            return cmp != 0 ? cmp : a.Sequence.CompareTo(b.Sequence);
        }

        private void Swap(int i, int j)
        {
            var tmp = _heap[i];
            _heap[i] = _heap[j];
            _heap[j] = tmp;
        }
    }

    public class PlanResult
    {
        public List<Coord> Path;
        public int NodesExpanded;
        public bool Replanned;
        public bool InfoLoss;
        public string Algorithm = "A*";
    }

    public class Navigator
    {
        private static readonly Coord[] Dirs =
        {
            new Coord(0, -1),
            new Coord(0, 1),
            new Coord(1, 0),
            new Coord(-1, 0)
        };

        public BudgetConfig Budget { get; set; }
        public List<Coord> CachedPath { get; set; }
        public Coord? CachedGoal { get; private set; }
        public int LastPlanStep { get; private set; } = -999;
        public int ReplansPerEpisode { get; private set; }
        public int InfoLossDecisions { get; private set; }
        public int TotalNodesExpanded { get; private set; }

        public Navigator(BudgetConfig budget = null)
        {
            Budget = budget ?? new BudgetConfig();
        }

        public void ResetEpisode()
        {
            CachedPath = null;
            CachedGoal = null;
            LastPlanStep = -999;
            ReplansPerEpisode = 0;
            InfoLossDecisions = 0;
            TotalNodesExpanded = 0;
        }

        private static float CellCost(
            Coord coord,
            BeliefStore beliefStore,
            float hazardCost,
            float crackCost,
            float hazardMultiplier,
            AntiStuckMonitor antiStuck,
            int step)
        {
            if (antiStuck != null && antiStuck.IsBlacklisted(coord, step))
                return 100.0f;

            var cell = beliefStore.Get(coord);
            if (cell == null)
                return 1.25f;

            float cost = 1.0f;
            if (cell.TileType == TileType.Hazard || cell.Overlay == OverlayType.Fire)
            {
                float dmg = cell.ObservedDamage > 0 ? cell.ObservedDamage : hazardCost;
                cost += dmg * hazardMultiplier;
            }
            else if (cell.Overlay == OverlayType.Crack)
            {
                cost += crackCost * Math.Min(3.0f, hazardMultiplier);
            }
            else if (cell.Overlay == OverlayType.Trap)
            {
                cost += 12.0f * hazardMultiplier;
            }
            return cost;
        }

        public PlanResult Plan(
            Coord start,
            Coord goal,
            BeliefStore beliefStore,
            int step,
            bool hasKey = false,
            float hazardCost = 5.0f,
            float crackCost = 3.0f,
            float hazardMultiplier = 1.0f,
            AntiStuckMonitor antiStuck = null,
            bool forceReplan = false)
        {
            if (!forceReplan &&
                !beliefStore.BoundaryChanged &&
                CachedPath != null &&
                CachedGoal.HasValue && CachedGoal.Value == goal &&
                (step - LastPlanStep) < Budget.RePlanInterval)
            {
                int idx = CachedPath.IndexOf(start);
                if (idx >= 0 && CachedPath.Count - idx >= 2)
                {
                    var sub = CachedPath.GetRange(idx, CachedPath.Count - idx);
                    if (beliefStore.IsPassable(sub[1], hasKey) &&
                        (antiStuck == null || !antiStuck.IsBlacklisted(sub[1], step)))
                    {
                        return new PlanResult
                        {
                            Path = sub,
                            NodesExpanded = 0,
                            Replanned = false,
                            InfoLoss = false,
                            Algorithm = "A*"
                        };
                    }
                }
            }

            ReplansPerEpisode++;
            LastPlanStep = step;
            CachedGoal = goal;

            int maxNodes = Budget.Unbounded ? 10_000_000 : Budget.MaxNodesExpandedPerTick;

            var openHeap = new FastPriorityQueue<Coord>();
            openHeap.Enqueue(start, start.ManhattanDistance(goal), 0.0f);

            var cameFrom = new Dictionary<Coord, Coord>();
            var gScore = new Dictionary<Coord, float> { [start] = 0.0f };
            var closed = new HashSet<Coord>();

            int nodesExpanded = 0;
            Coord bestPartial = start;
            float bestH = start.ManhattanDistance(goal);
            bool infoLoss = false;

            while (openHeap.Count > 0)
            {
                if (nodesExpanded >= maxNodes)
                {
                    infoLoss = true;
                    InfoLossDecisions++;
                    break;
                }

                var curr = openHeap.Dequeue(out _, out float currG);
                if (closed.Contains(curr))
                    continue;
                closed.Add(curr);
                nodesExpanded++;

                float currH = curr.ManhattanDistance(goal);
                if (currH < bestH && curr != start)
                {
                    bestH = currH;
                    bestPartial = curr;
                }

                if (curr == goal)
                {
                    var path = Reconstruct(cameFrom, curr);
                    CachedPath = path;
                    TotalNodesExpanded += nodesExpanded;
                    return new PlanResult
                    {
                        Path = path,
                        NodesExpanded = nodesExpanded,
                        Replanned = true,
                        InfoLoss = false,
                        Algorithm = "A*"
                    };
                }

                for (int i = 0; i < Dirs.Length; i++)
                {
                    var nxt = new Coord(curr.X + Dirs[i].X, curr.Y + Dirs[i].Y);
                    if (closed.Contains(nxt) || !beliefStore.IsPassable(nxt, hasKey))
                        continue;

                    float stepCost = CellCost(nxt, beliefStore, hazardCost, crackCost, hazardMultiplier, antiStuck, step);
                    float tentativeG = currG + stepCost;

                    if (!gScore.TryGetValue(nxt, out float existingG) || tentativeG < existingG)
                    {
                        cameFrom[nxt] = curr;
                        gScore[nxt] = tentativeG;
                        float fVal = tentativeG + nxt.ManhattanDistance(goal);
                        openHeap.Enqueue(nxt, fVal, tentativeG);
                    }
                }
            }

            TotalNodesExpanded += nodesExpanded;
            if (infoLoss && bestPartial != start)
            {
                var partialPath = Reconstruct(cameFrom, bestPartial);
                CachedPath = partialPath;
                return new PlanResult
                {
                    Path = partialPath,
                    NodesExpanded = nodesExpanded,
                    Replanned = true,
                    InfoLoss = true,
                    Algorithm = "A*"
                };
            }

            CachedPath = null;
            return new PlanResult
            {
                Path = null,
                NodesExpanded = nodesExpanded,
                Replanned = true,
                InfoLoss = infoLoss,
                Algorithm = "A*"
            };
        }

        public PlanResult FindFrontierBfs(
            Coord start,
            BeliefStore beliefStore,
            bool hasKey = false,
            AntiStuckMonitor antiStuck = null,
            int step = 0,
            int maxNodes = 120)
        {
            var queue = new Queue<Coord>();
            queue.Enqueue(start);
            var cameFrom = new Dictionary<Coord, Coord>();
            var visited = new HashSet<Coord> { start };
            int nodes = 0;

            while (queue.Count > 0 && nodes < maxNodes)
            {
                var curr = queue.Dequeue();
                nodes++;

                for (int i = 0; i < Dirs.Length; i++)
                {
                    var nxt = new Coord(curr.X + Dirs[i].X, curr.Y + Dirs[i].Y);
                    if (visited.Contains(nxt))
                        continue;
                    if (antiStuck != null && antiStuck.IsBlacklisted(nxt, step))
                        continue;

                    var cell = beliefStore.Get(nxt);
                    if (cell == null)
                    {
                        cameFrom[nxt] = curr;
                        var path = Reconstruct(cameFrom, nxt);
                        TotalNodesExpanded += nodes;
                        return new PlanResult
                        {
                            Path = path,
                            NodesExpanded = nodes,
                            Replanned = true,
                            InfoLoss = false,
                            Algorithm = "BFS"
                        };
                    }

                    if (beliefStore.IsPassable(nxt, hasKey))
                    {
                        visited.Add(nxt);
                        cameFrom[nxt] = curr;
                        queue.Enqueue(nxt);
                    }
                }
            }

            TotalNodesExpanded += nodes;
            return new PlanResult
            {
                Path = null,
                NodesExpanded = nodes,
                Replanned = true,
                InfoLoss = false,
                Algorithm = "BFS"
            };
        }

        private static List<Coord> Reconstruct(Dictionary<Coord, Coord> cameFrom, Coord current)
        {
            var path = new List<Coord> { current };
            while (cameFrom.TryGetValue(current, out var prev))
            {
                current = prev;
                path.Add(current);
            }
            path.Reverse();
            return path;
        }
    }
}
