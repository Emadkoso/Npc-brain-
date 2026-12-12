// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using System;
using System.Collections.Generic;

namespace Sentience.CognitiveAI
{
    public class EscapeDirective
    {
        public bool IsEscaping;
        public Coord? BlacklistedCoord;
        public int Ttl;
        public string Reason;
    }

    public class AntiStuckMonitor
    {
        private readonly int _stallThreshold;
        private readonly int _oscillationWindow;
        private readonly Queue<Coord> _history = new Queue<Coord>();
        private readonly int _maxHistory;
        private readonly Dictionary<Coord, int> _blacklist = new Dictionary<Coord, int>();

        private int _blockedStreak;
        private int _pathFailStreak;
        private Coord? _activeEscapeStartPos;
        private int? _activeEscapeStep;

        public int StuckEvents { get; private set; }
        public int EscapeAttempts { get; private set; }
        public int EscapeSuccesses { get; private set; }
        public IReadOnlyDictionary<Coord, int> Blacklist => _blacklist;

        public AntiStuckMonitor(int stallThreshold = 3, int oscillationWindow = 6)
        {
            _stallThreshold = stallThreshold;
            _oscillationWindow = oscillationWindow;
            _maxHistory = Math.Max(stallThreshold, oscillationWindow);
        }

        public void RecordStep(int step, Coord position, bool blocked, bool pathFailed)
        {
            if (_history.Count >= _maxHistory)
                _history.Dequeue();
            _history.Enqueue(position);

            _blockedStreak = blocked ? _blockedStreak + 1 : 0;
            _pathFailStreak = pathFailed ? _pathFailStreak + 1 : 0;

            var expired = new List<Coord>();
            foreach (var kv in _blacklist)
            {
                if (step >= kv.Value)
                    expired.Add(kv.Key);
            }
            foreach (var c in expired)
                _blacklist.Remove(c);

            if (_activeEscapeStartPos.HasValue && _activeEscapeStep.HasValue)
            {
                int dist = position.ManhattanDistance(_activeEscapeStartPos.Value);
                if (dist >= 2)
                {
                    EscapeSuccesses++;
                    _activeEscapeStartPos = null;
                    _activeEscapeStep = null;
                }
                else if (step - _activeEscapeStep.Value > 6)
                {
                    _activeEscapeStartPos = null;
                    _activeEscapeStep = null;
                }
            }
        }

        public bool IsStuck()
        {
            if (_blockedStreak >= 2 || _pathFailStreak >= 2)
                return true;

            if (_history.Count >= _stallThreshold)
            {
                var arr = _history.ToArray();
                int start = arr.Length - _stallThreshold;
                var first = arr[start];
                bool allSame = true;
                for (int i = start + 1; i < arr.Length; i++)
                {
                    if (arr[i] != first) { allSame = false; break; }
                }
                if (allSame) return true;
            }

            if (_history.Count >= _oscillationWindow)
            {
                var arr = _history.ToArray();
                var unique = new HashSet<Coord>();
                int start = arr.Length - _oscillationWindow;
                for (int i = start; i < arr.Length; i++)
                    unique.Add(arr[i]);
                if (unique.Count <= 2) return true;
            }

            return false;
        }

        public EscapeDirective TriggerEscape(Coord currentPos, Coord? failedTarget, int step, int ttl = 5)
        {
            StuckEvents++;
            EscapeAttempts++;
            _activeEscapeStartPos = currentPos;
            _activeEscapeStep = step;

            if (failedTarget.HasValue && failedTarget.Value != currentPos)
                _blacklist[failedTarget.Value] = step + ttl;

            return new EscapeDirective
            {
                IsEscaping = true,
                BlacklistedCoord = failedTarget,
                Ttl = ttl,
                Reason = "stall_or_oscillation_detected"
            };
        }

        public bool IsBlacklisted(Coord coord, int step)
        {
            if (!_blacklist.TryGetValue(coord, out int exp))
                return false;
            if (step >= exp)
            {
                _blacklist.Remove(coord);
                return false;
            }
            return true;
        }
    }
}
