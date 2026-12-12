#ifndef SENTIENCE_C_API_H
#define SENTIENCE_C_API_H

#include <stdint.h>

#ifdef _WIN32
  #ifdef SENTIENCE_EXPORTS
    #define SENTIENCE_API __declspec(dllexport)
  #else
    #define SENTIENCE_API __declspec(dllimport)
  #endif
#else
  #define SENTIENCE_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

/* Tile types matching sentience.types.TileType */
typedef enum SentienceTileType {
    SENTIENCE_TILE_EMPTY   = 0,
    SENTIENCE_TILE_WALL    = 1,
    SENTIENCE_TILE_HAZARD  = 2,
    SENTIENCE_TILE_GOAL    = 3,
    SENTIENCE_TILE_KEY     = 4,
    SENTIENCE_TILE_DOOR    = 5,
    SENTIENCE_TILE_CACHE   = 6,
    SENTIENCE_TILE_SIGN    = 7,
    SENTIENCE_TILE_PIT     = 8,
    SENTIENCE_TILE_RELAY   = 9,
    SENTIENCE_TILE_GATE    = 10,
    SENTIENCE_TILE_UNKNOWN = 11
} SentienceTileType;

/* Overlay types matching sentience.types.OverlayType */
typedef enum SentienceOverlayType {
    SENTIENCE_OVERLAY_NONE  = 0,
    SENTIENCE_OVERLAY_CRACK = 1,
    SENTIENCE_OVERLAY_FIRE  = 2,
    SENTIENCE_OVERLAY_TRAP  = 3
} SentienceOverlayType;

/* Action types matching sentience.types.ActionType */
typedef enum SentienceActionType {
    SENTIENCE_ACTION_MOVE_N   = 0,
    SENTIENCE_ACTION_MOVE_S   = 1,
    SENTIENCE_ACTION_MOVE_E   = 2,
    SENTIENCE_ACTION_MOVE_W   = 3,
    SENTIENCE_ACTION_WAIT     = 4,
    SENTIENCE_ACTION_INTERACT = 5
} SentienceActionType;

/* Event codes matching WorldObservation.last_action_event */
typedef enum SentienceEventType {
    SENTIENCE_EVENT_NONE            = 0,
    SENTIENCE_EVENT_MOVED           = 1,
    SENTIENCE_EVENT_BLOCKED         = 2,
    SENTIENCE_EVENT_HAZARD          = 3,
    SENTIENCE_EVENT_CRACK           = 4,
    SENTIENCE_EVENT_TRAP            = 5,
    SENTIENCE_EVENT_PICKED_KEY      = 6,
    SENTIENCE_EVENT_UNLOCKED_DOOR   = 7,
    SENTIENCE_EVENT_COLLECTED_CACHE = 8,
    SENTIENCE_EVENT_GOAL_REACHED    = 9
} SentienceEventType;

/* Algorithm codes */
typedef enum SentienceAlgorithmType {
    SENTIENCE_ALGO_ASTAR        = 0,
    SENTIENCE_ALGO_ASTAR_CACHED = 1,
    SENTIENCE_ALGO_BFS          = 2,
    SENTIENCE_ALGO_WAIT         = 3,
    SENTIENCE_ALGO_INTERACT     = 4,
    SENTIENCE_ALGO_ESCAPE       = 5
} SentienceAlgorithmType;

/* Blittable POD cell perception (32 bytes, cache-aligned) */
typedef struct SentienceCellInput {
    int32_t x;
    int32_t y;
    uint8_t tile_type;       /* SentienceTileType */
    uint8_t overlay;         /* SentienceOverlayType */
    uint8_t has_sign_claim;  /* 0 or 1 */
    uint8_t sign_kind;       /* SentienceTileType */
    int32_t sign_x;
    int32_t sign_y;
    int32_t sign_source_id;  /* -1 if none */
    float   hazard_damage;   /* <= 0 if unknown/none */
    uint8_t relay_active;    /* 0 or 1 */
    uint8_t gate_open;       /* 0 or 1 */
    uint8_t reserved[2];
} SentienceCellInput;

/* Blittable POD observation input */
typedef struct SentienceObservationInput {
    int32_t step;
    int32_t pos_x;
    int32_t pos_y;
    float   energy;
    float   max_energy;
    int32_t goal_x;
    int32_t goal_y;
    uint8_t has_goal;
    uint8_t has_key;
    uint8_t goal_reached;
    uint8_t last_action_event; /* SentienceEventType */
    float   last_damage;
    int32_t visible_cell_count;
    const SentienceCellInput* visible_cells;
} SentienceObservationInput;

/* Blittable POD command output */
typedef struct SentienceCommandOutput {
    uint8_t action;           /* SentienceActionType */
    uint8_t algorithm_used;   /* SentienceAlgorithmType */
    uint8_t is_escaping_stuck;
    uint8_t info_loss;
    int32_t target_x;
    int32_t target_y;
    uint8_t has_target;
    uint8_t cached_fast_hit;  /* 1 if stepped via fast path */
    uint8_t reserved[2];
    float   confidence;
    float   stress;
    float   uncertainty;
    int32_t nodes_expanded;
    double  tick_time_ms;
} SentienceCommandOutput;

/* Configuration */
typedef struct SentienceBudgetConfig {
    int32_t max_nodes_expanded_per_tick; /* default 200 */
    int32_t max_belief_updates_per_tick; /* default 50 */
    int32_t max_belief_size;             /* default 10000 */
    int32_t re_plan_interval;            /* default 5 */
    int32_t local_uncertainty_radius;    /* default 5 */
    uint8_t lite_mode;                   /* 1 = skip prediction/meta/source trust for background NPCs */
    uint8_t reserved[3];
} SentienceBudgetConfig;

/* Diagnostic / Debug snapshot */
typedef struct SentienceBrainStats {
    int32_t total_ticks;
    int32_t belief_cell_count;
    int32_t false_trust_count;
    float   energy;
    float   stress;
    float   confidence;
    float   uncertainty;
    float   memory_pressure;
    int32_t total_nodes_expanded;
    int32_t replans_per_episode;
    uint64_t estimated_memory_bytes;
} SentienceBrainStats;

typedef struct SentienceBrainHandle SentienceBrainHandle;
typedef struct SentienceAdapterHandle SentienceAdapterHandle;

/*
 * Additive Universal NPC Adapter ABI. Existing sentience_brain_* declarations
 * remain unchanged. Input pointers are borrowed for the duration of a call;
 * output storage and save buffers are owned by the caller.
 */
#define SENTIENCE_ADAPTER_ABI_MAJOR 1u
#define SENTIENCE_ADAPTER_ABI_MINOR 0u

typedef enum SentienceStatus {
    SENTIENCE_STATUS_OK = 0,
    SENTIENCE_STATUS_INVALID_ARGUMENT = 1,
    SENTIENCE_STATUS_ABI_MISMATCH = 2,
    SENTIENCE_STATUS_STRUCT_TOO_SMALL = 3,
    SENTIENCE_STATUS_INVALID_STATE = 4,
    SENTIENCE_STATUS_STALE_OBSERVATION = 5,
    SENTIENCE_STATUS_UNKNOWN_DECISION = 6,
    SENTIENCE_STATUS_DUPLICATE_FEEDBACK = 7,
    SENTIENCE_STATUS_INVALID_TRANSITION = 8,
    SENTIENCE_STATUS_BUFFER_TOO_SMALL = 9,
    SENTIENCE_STATUS_UNSUPPORTED_STATE_VERSION = 10,
    SENTIENCE_STATUS_CORRUPT_STATE = 11,
    SENTIENCE_STATUS_ALLOCATION_FAILURE = 12
} SentienceStatus;

typedef struct SentienceDecisionId {
    uint64_t high;
    uint64_t low;
} SentienceDecisionId;

typedef struct SentienceAdapterConfig {
    uint32_t struct_size;
    uint32_t abi_major;
    uint64_t seed;
    float max_energy;
    SentienceBudgetConfig budget;
    uint8_t reserved[4];
} SentienceAdapterConfig;

typedef struct SentienceAdapterObservation {
    uint32_t struct_size;
    uint32_t abi_major;
    uint64_t observation_sequence;
    SentienceDecisionId caused_by_decision;
    uint8_t has_caused_by_decision;
    uint8_t reserved[7];
    SentienceObservationInput world;
} SentienceAdapterObservation;

typedef struct SentienceAdapterDecision {
    uint32_t struct_size;
    uint32_t abi_major;
    SentienceDecisionId decision_id;
    SentienceDecisionId supersedes_decision_id;
    uint64_t observation_sequence;
    uint8_t has_superseded_decision;
    uint8_t reserved[7];
    SentienceCommandOutput command;
} SentienceAdapterDecision;

typedef enum SentienceFeedbackStatus {
    SENTIENCE_FEEDBACK_ACCEPTED = 0,
    SENTIENCE_FEEDBACK_REJECTED = 1,
    SENTIENCE_FEEDBACK_COMPLETED = 2,
    SENTIENCE_FEEDBACK_INTERRUPTED = 3,
    SENTIENCE_FEEDBACK_FAILED = 4
} SentienceFeedbackStatus;

typedef struct SentienceAdapterFeedback {
    uint32_t struct_size;
    uint32_t abi_major;
    SentienceDecisionId decision_id;
    uint32_t status;
    uint32_t reserved;
} SentienceAdapterFeedback;

/* Lifecycle */
SENTIENCE_API SentienceBudgetConfig sentience_default_config(void);
SENTIENCE_API SentienceBrainHandle* sentience_brain_create(uint64_t seed, float max_energy, const SentienceBudgetConfig* config);
SENTIENCE_API void sentience_brain_destroy(SentienceBrainHandle* brain);
SENTIENCE_API void sentience_brain_reset_episode(SentienceBrainHandle* brain, float max_energy, uint8_t preserve_sources);

/* Single-NPC Step */
SENTIENCE_API void sentience_brain_step(
    SentienceBrainHandle* brain,
    const SentienceObservationInput* obs,
    SentienceCommandOutput* out_cmd
);

/* Fast cached step (skips full replan when cached path is valid) */
SENTIENCE_API void sentience_brain_step_cached_fast(
    SentienceBrainHandle* brain,
    const SentienceObservationInput* obs,
    SentienceCommandOutput* out_cmd
);

/* Batch stepping for N NPCs on a single thread */
SENTIENCE_API void sentience_brain_step_batch(
    SentienceBrainHandle** brains,
    const SentienceObservationInput* observations,
    SentienceCommandOutput* out_commands,
    int32_t count,
    uint8_t use_cached_fast
);

/* Frame-sliced / time-sliced batch stepping: processes as many NPCs as fit in max_budget_us,
   starting from *in_out_cursor and advancing *in_out_cursor modulo count.
   Returns the number of NPCs stepped in this frame. */
SENTIENCE_API int32_t sentience_brain_step_batch_sliced(
    SentienceBrainHandle** brains,
    const SentienceObservationInput* observations,
    SentienceCommandOutput* out_commands,
    int32_t count,
    int32_t* in_out_cursor,
    double max_budget_us,
    uint8_t use_cached_fast
);

/* Debug inspection */
SENTIENCE_API void sentience_brain_get_stats(const SentienceBrainHandle* brain, SentienceBrainStats* out_stats);
SENTIENCE_API float sentience_brain_get_source_trust(const SentienceBrainHandle* brain, int32_t source_id);

/* Universal NPC Adapter lifecycle. A handle belongs to exactly one NPC. */
SENTIENCE_API uint32_t sentience_adapter_get_abi_version(void);
SENTIENCE_API SentienceStatus sentience_adapter_create(
    const SentienceAdapterConfig* config,
    SentienceAdapterHandle** out_adapter
);
SENTIENCE_API SentienceStatus sentience_adapter_observe(
    SentienceAdapterHandle* adapter,
    const SentienceAdapterObservation* observation
);
SENTIENCE_API SentienceStatus sentience_adapter_decide(
    SentienceAdapterHandle* adapter,
    SentienceAdapterDecision* out_decision
);
SENTIENCE_API SentienceStatus sentience_adapter_request_cancel(
    SentienceAdapterHandle* adapter,
    SentienceDecisionId decision_id
);
SENTIENCE_API SentienceStatus sentience_adapter_feedback(
    SentienceAdapterHandle* adapter,
    const SentienceAdapterFeedback* feedback
);
SENTIENCE_API SentienceStatus sentience_adapter_save(
    const SentienceAdapterHandle* adapter,
    uint8_t* buffer,
    uint64_t buffer_capacity,
    uint64_t* out_required_size
);
SENTIENCE_API SentienceStatus sentience_adapter_load(
    const uint8_t* buffer,
    uint64_t buffer_size,
    SentienceAdapterHandle** out_adapter
);
SENTIENCE_API SentienceStatus sentience_adapter_destroy(
    SentienceAdapterHandle** adapter
);

#ifdef __cplusplus
}
#endif

#endif /* SENTIENCE_C_API_H */
