using System;
using System.Runtime.InteropServices;

namespace Sentience.CognitiveAI.Native
{
    public enum SentienceTileType : byte
    {
        Empty = 0, Wall = 1, Hazard = 2, Goal = 3, Key = 4, Door = 5,
        Cache = 6, Sign = 7, Pit = 8, Relay = 9, Gate = 10, Unknown = 11
    }

    public enum SentienceOverlayType : byte
    {
        None = 0, Crack = 1, Fire = 2, Trap = 3
    }

    public enum SentienceActionType : byte
    {
        MoveN = 0, MoveS = 1, MoveE = 2, MoveW = 3, Wait = 4, Interact = 5
    }

    public enum SentienceEventType : byte
    {
        None = 0, Moved = 1, Blocked = 2, Hazard = 3, Crack = 4, Trap = 5,
        PickedKey = 6, UnlockedDoor = 7, CollectedCache = 8, GoalReached = 9
    }

    /// <summary>
    /// Blittable 32-byte cell perception matching SentienceCellInput in sentience_c_api.h.
    /// Zero GC allocation across the P/Invoke boundary.
    /// </summary>
    [StructLayout(LayoutKind.Sequential)]
    public struct SentienceCellInput
    {
        public int x;
        public int y;
        public byte tile_type;
        public byte overlay;
        public byte has_sign_claim;
        public byte sign_kind;
        public int sign_x;
        public int sign_y;
        public int sign_source_id;
        public float hazard_damage;
        public byte relay_active;
        public byte gate_open;
        public byte reserved0;
        public byte reserved1;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct SentienceObservationInput
    {
        public int step;
        public int pos_x;
        public int pos_y;
        public float energy;
        public float max_energy;
        public int goal_x;
        public int goal_y;
        public byte has_goal;
        public byte has_key;
        public byte goal_reached;
        public byte last_action_event;
        public float last_damage;
        public int visible_cell_count;
        public IntPtr visible_cells; // SentienceCellInput*
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct SentienceCommandOutput
    {
        public byte action;
        public byte algorithm_used;
        public byte is_escaping_stuck;
        public byte info_loss;
        public int target_x;
        public int target_y;
        public byte has_target;
        public byte cached_fast_hit;
        public byte reserved0;
        public byte reserved1;
        public float confidence;
        public float stress;
        public float uncertainty;
        public int nodes_expanded;
        public double tick_time_ms;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct SentienceBudgetConfig
    {
        public int max_nodes_expanded_per_tick;
        public int max_belief_updates_per_tick;
        public int max_belief_size;
        public int re_plan_interval;
        public int local_uncertainty_radius;
        public byte lite_mode;
        public byte reserved0;
        public byte reserved1;
        public byte reserved2;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct SentienceBrainStats
    {
        public int total_ticks;
        public int belief_cell_count;
        public int false_trust_count;
        public float energy;
        public float stress;
        public float confidence;
        public float uncertainty;
        public float memory_pressure;
        public int total_nodes_expanded;
        public int replans_per_episode;
        public ulong estimated_memory_bytes;
    }

    /// <summary>
    /// Raw P/Invoke bindings to native C++17 sentience_core library.
    /// </summary>
    public static class SentienceNative
    {
        private const string LibName = "sentience_core";

        [DllImport(LibName, CallingConvention = CallingConvention.Cdecl)]
        public static extern SentienceBudgetConfig sentience_default_config();

        [DllImport(LibName, CallingConvention = CallingConvention.Cdecl)]
        public static extern IntPtr sentience_brain_create(ulong seed, float maxEnergy, ref SentienceBudgetConfig config);

        [DllImport(LibName, CallingConvention = CallingConvention.Cdecl)]
        public static extern void sentience_brain_destroy(IntPtr brain);

        [DllImport(LibName, CallingConvention = CallingConvention.Cdecl)]
        public static extern void sentience_brain_reset_episode(IntPtr brain, float maxEnergy, byte preserveSources);

        [DllImport(LibName, CallingConvention = CallingConvention.Cdecl)]
        public static extern void sentience_brain_step(IntPtr brain, ref SentienceObservationInput obs, out SentienceCommandOutput outCmd);

        [DllImport(LibName, CallingConvention = CallingConvention.Cdecl)]
        public static extern void sentience_brain_step_cached_fast(IntPtr brain, ref SentienceObservationInput obs, out SentienceCommandOutput outCmd);

        [DllImport(LibName, CallingConvention = CallingConvention.Cdecl)]
        public static extern void sentience_brain_step_batch(
            IntPtr[] brains,
            [In] SentienceObservationInput[] observations,
            [Out] SentienceCommandOutput[] outCommands,
            int count,
            byte useCachedFast
        );

        [DllImport(LibName, CallingConvention = CallingConvention.Cdecl)]
        public static extern int sentience_brain_step_batch_sliced(
            IntPtr[] brains,
            [In] SentienceObservationInput[] observations,
            [Out] SentienceCommandOutput[] outCommands,
            int count,
            ref int inOutCursor,
            double maxBudgetUs,
            byte useCachedFast
        );

        [DllImport(LibName, CallingConvention = CallingConvention.Cdecl)]
        public static extern void sentience_brain_get_stats(IntPtr brain, out SentienceBrainStats outStats);

        [DllImport(LibName, CallingConvention = CallingConvention.Cdecl)]
        public static extern float sentience_brain_get_source_trust(IntPtr brain, int sourceId);
    }
}
