#include "sentience_c_api.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>

#define CHECK(condition)                                                        \
    do {                                                                        \
        if (!(condition)) {                                                     \
            fprintf(stderr, "check failed at %s:%d: %s\n", __FILE__, __LINE__, \
                    #condition);                                                \
            return 1;                                                           \
        }                                                                       \
    } while (0)

static SentienceAdapterConfig make_config(void) {
    SentienceAdapterConfig config;
    memset(&config, 0, sizeof(config));
    config.struct_size = (uint32_t)sizeof(config);
    config.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
    config.seed = 13;
    config.max_energy = 100.0f;
    config.budget = sentience_default_config();
    return config;
}

static SentienceAdapterObservation make_observation(uint64_t sequence) {
    SentienceAdapterObservation observation;
    memset(&observation, 0, sizeof(observation));
    observation.struct_size = (uint32_t)sizeof(observation);
    observation.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
    observation.observation_sequence = sequence;
    observation.world.step = (int32_t)sequence;
    observation.world.pos_x = 0;
    observation.world.pos_y = 0;
    observation.world.energy = 100.0f;
    observation.world.max_energy = 100.0f;
    return observation;
}

static SentienceAdapterDecision make_decision_output(void) {
    SentienceAdapterDecision output;
    memset(&output, 0, sizeof(output));
    output.struct_size = (uint32_t)sizeof(output);
    output.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
    return output;
}

static SentienceAdapterFeedback make_feedback(
    SentienceDecisionId id,
    uint32_t status
) {
    SentienceAdapterFeedback feedback;
    memset(&feedback, 0, sizeof(feedback));
    feedback.struct_size = (uint32_t)sizeof(feedback);
    feedback.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
    feedback.decision_id = id;
    feedback.status = status;
    return feedback;
}

static int test_lifecycle_and_feedback(void) {
    SentienceAdapterConfig config = make_config();
    SentienceAdapterHandle *handle = NULL;
    SentienceAdapterConfig invalid_config = config;
    invalid_config.abi_major += 1;
    CHECK(sentience_adapter_create(&invalid_config, &handle) ==
          SENTIENCE_STATUS_ABI_MISMATCH);
    CHECK(handle == NULL);
    invalid_config = config;
    invalid_config.struct_size = 1;
    CHECK(sentience_adapter_create(&invalid_config, &handle) ==
          SENTIENCE_STATUS_STRUCT_TOO_SMALL);
    CHECK(handle == NULL);
    CHECK(sentience_adapter_create(&config, &handle) == SENTIENCE_STATUS_OK);
    CHECK(handle != NULL);

    SentienceAdapterDecision decision = make_decision_output();
    CHECK(sentience_adapter_decide(handle, &decision) == SENTIENCE_STATUS_INVALID_STATE);

    SentienceAdapterObservation first = make_observation(1);
    first.abi_major += 1;
    CHECK(sentience_adapter_observe(handle, &first) == SENTIENCE_STATUS_ABI_MISMATCH);
    first = make_observation(1);
    first.struct_size = 1;
    CHECK(sentience_adapter_observe(handle, &first) ==
          SENTIENCE_STATUS_STRUCT_TOO_SMALL);
    first = make_observation(1);
    first.world.energy = NAN;
    CHECK(sentience_adapter_observe(handle, &first) == SENTIENCE_STATUS_INVALID_ARGUMENT);

    first = make_observation(1);
    CHECK(sentience_adapter_observe(handle, &first) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_observe(handle, &first) == SENTIENCE_STATUS_STALE_OBSERVATION);
    CHECK(sentience_adapter_decide(handle, &decision) == SENTIENCE_STATUS_OK);
    CHECK(decision.decision_id.high != 0 && decision.decision_id.low != 0);

    SentienceAdapterFeedback feedback = make_feedback(
        decision.decision_id, SENTIENCE_FEEDBACK_ACCEPTED);
    CHECK(sentience_adapter_feedback(handle, &feedback) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_feedback(handle, &feedback) ==
          SENTIENCE_STATUS_DUPLICATE_FEEDBACK);

    SentienceAdapterObservation second = make_observation(2);
    second.has_caused_by_decision = 1;
    second.caused_by_decision = decision.decision_id;
    CHECK(sentience_adapter_observe(handle, &second) == SENTIENCE_STATUS_OK);

    SentienceAdapterDecision replacement = make_decision_output();
    CHECK(sentience_adapter_decide(handle, &replacement) == SENTIENCE_STATUS_OK);
    CHECK(replacement.has_superseded_decision == 1);
    CHECK(replacement.supersedes_decision_id.high == decision.decision_id.high);
    CHECK(replacement.supersedes_decision_id.low == decision.decision_id.low);

    CHECK(sentience_adapter_request_cancel(handle, decision.decision_id) ==
          SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_request_cancel(handle, decision.decision_id) ==
          SENTIENCE_STATUS_INVALID_TRANSITION);
    feedback = make_feedback(decision.decision_id, SENTIENCE_FEEDBACK_INTERRUPTED);
    CHECK(sentience_adapter_feedback(handle, &feedback) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_feedback(handle, &feedback) ==
          SENTIENCE_STATUS_DUPLICATE_FEEDBACK);
    CHECK(sentience_adapter_request_cancel(handle, decision.decision_id) ==
          SENTIENCE_STATUS_INVALID_TRANSITION);

    feedback = make_feedback(replacement.decision_id, SENTIENCE_FEEDBACK_ACCEPTED);
    CHECK(sentience_adapter_feedback(handle, &feedback) == SENTIENCE_STATUS_OK);
    feedback = make_feedback(replacement.decision_id, SENTIENCE_FEEDBACK_COMPLETED);
    CHECK(sentience_adapter_feedback(handle, &feedback) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_feedback(handle, &feedback) ==
          SENTIENCE_STATUS_DUPLICATE_FEEDBACK);
    CHECK(sentience_adapter_request_cancel(handle, replacement.decision_id) ==
          SENTIENCE_STATUS_INVALID_TRANSITION);

    feedback = make_feedback((SentienceDecisionId){UINT64_MAX, UINT64_MAX},
                             SENTIENCE_FEEDBACK_FAILED);
    CHECK(sentience_adapter_feedback(handle, &feedback) ==
          SENTIENCE_STATUS_UNKNOWN_DECISION);

    CHECK(sentience_adapter_destroy(&handle) == SENTIENCE_STATUS_OK);
    CHECK(handle == NULL);
    CHECK(sentience_adapter_destroy(&handle) == SENTIENCE_STATUS_OK);
    return 0;
}

static int test_independent_handles_and_decision_ids(void) {
    SentienceAdapterConfig config_a = make_config();
    SentienceAdapterConfig config_b = make_config();
    config_b.seed = 99;
    SentienceAdapterHandle *a = NULL;
    SentienceAdapterHandle *b = NULL;
    SentienceAdapterHandle *control = NULL;
    CHECK(sentience_adapter_create(&config_a, &a) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_create(&config_b, &b) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_create(&config_b, &control) == SENTIENCE_STATUS_OK);

    SentienceCellInput cells_a[4];
    memset(cells_a, 0, sizeof(cells_a));
    cells_a[0].tile_type = SENTIENCE_TILE_EMPTY;
    cells_a[0].sign_source_id = -1;
    cells_a[1].x = 1;
    cells_a[1].tile_type = SENTIENCE_TILE_WALL;
    cells_a[1].sign_source_id = -1;
    cells_a[2].y = 1;
    cells_a[2].tile_type = SENTIENCE_TILE_EMPTY;
    cells_a[2].sign_source_id = -1;
    cells_a[3].x = 2;
    cells_a[3].tile_type = SENTIENCE_TILE_GOAL;
    cells_a[3].sign_source_id = -1;

    SentienceCellInput cells_b[3];
    memset(cells_b, 0, sizeof(cells_b));
    cells_b[0].tile_type = SENTIENCE_TILE_EMPTY;
    cells_b[0].sign_source_id = -1;
    cells_b[1].x = 1;
    cells_b[1].tile_type = SENTIENCE_TILE_EMPTY;
    cells_b[1].sign_source_id = -1;
    cells_b[2].x = 2;
    cells_b[2].tile_type = SENTIENCE_TILE_GOAL;
    cells_b[2].sign_source_id = -1;

    SentienceAdapterObservation obs_a = make_observation(1);
    obs_a.world.has_goal = 1;
    obs_a.world.goal_x = 2;
    obs_a.world.goal_y = 0;
    obs_a.world.visible_cells = cells_a;
    obs_a.world.visible_cell_count = 4;
    SentienceAdapterObservation obs_b = make_observation(1);
    obs_b.world.has_goal = 1;
    obs_b.world.goal_x = 2;
    obs_b.world.goal_y = 0;
    obs_b.world.visible_cells = cells_b;
    obs_b.world.visible_cell_count = 3;

    CHECK(sentience_adapter_observe(a, &obs_a) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_observe(b, &obs_b) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_observe(control, &obs_b) == SENTIENCE_STATUS_OK);

    uint64_t state_b_size = 0, control_state_size = 0;
    CHECK(sentience_adapter_save(b, NULL, 0, &state_b_size) ==
          SENTIENCE_STATUS_BUFFER_TOO_SMALL);
    CHECK(sentience_adapter_save(control, NULL, 0, &control_state_size) ==
          SENTIENCE_STATUS_BUFFER_TOO_SMALL);
    CHECK(state_b_size == control_state_size);
    uint8_t *state_b = (uint8_t *)malloc((size_t)state_b_size);
    uint8_t *control_state = (uint8_t *)malloc((size_t)control_state_size);
    if (state_b == NULL || control_state == NULL) {
        free(control_state);
        free(state_b);
        CHECK(0);
    }
    CHECK(sentience_adapter_save(b, state_b, state_b_size, &state_b_size) ==
          SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_save(control, control_state, control_state_size,
                                 &control_state_size) == SENTIENCE_STATUS_OK);
    CHECK(memcmp(state_b, control_state, (size_t)state_b_size) == 0);
    free(control_state);
    free(state_b);

    SentienceAdapterDecision decision_a = make_decision_output();
    SentienceAdapterDecision decision_b = make_decision_output();
    CHECK(sentience_adapter_decide(a, &decision_a) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_decide(b, &decision_b) == SENTIENCE_STATUS_OK);
    CHECK(decision_a.decision_id.high != decision_b.decision_id.high ||
          decision_a.decision_id.low != decision_b.decision_id.low);
    CHECK(decision_a.command.action != decision_b.command.action);

    SentienceAdapterFeedback cross_handle = make_feedback(
        decision_a.decision_id, SENTIENCE_FEEDBACK_COMPLETED);
    CHECK(sentience_adapter_feedback(b, &cross_handle) ==
          SENTIENCE_STATUS_UNKNOWN_DECISION);

    CHECK(sentience_adapter_destroy(&a) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_destroy(&b) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_destroy(&control) == SENTIENCE_STATUS_OK);
    return 0;
}

static int test_concurrent_decisions_and_out_of_order_feedback(void) {
    SentienceAdapterConfig config = make_config();
    SentienceAdapterHandle *handle = NULL;
    CHECK(sentience_adapter_create(&config, &handle) == SENTIENCE_STATUS_OK);

    SentienceAdapterObservation observation = make_observation(1);
    CHECK(sentience_adapter_observe(handle, &observation) == SENTIENCE_STATUS_OK);
    SentienceAdapterDecision first = make_decision_output();
    CHECK(sentience_adapter_decide(handle, &first) == SENTIENCE_STATUS_OK);

    observation = make_observation(2);
    observation.has_caused_by_decision = 1;
    observation.caused_by_decision = first.decision_id;
    CHECK(sentience_adapter_observe(handle, &observation) == SENTIENCE_STATUS_OK);
    SentienceAdapterDecision second = make_decision_output();
    CHECK(sentience_adapter_decide(handle, &second) == SENTIENCE_STATUS_OK);
    CHECK(second.has_superseded_decision == 1);
    CHECK(second.supersedes_decision_id.high == first.decision_id.high);
    CHECK(second.supersedes_decision_id.low == first.decision_id.low);

    observation = make_observation(3);
    observation.has_caused_by_decision = 1;
    observation.caused_by_decision = second.decision_id;
    CHECK(sentience_adapter_observe(handle, &observation) == SENTIENCE_STATUS_OK);
    SentienceAdapterDecision third = make_decision_output();
    CHECK(sentience_adapter_decide(handle, &third) == SENTIENCE_STATUS_OK);
    CHECK(third.has_superseded_decision == 1);
    CHECK(third.supersedes_decision_id.high == second.decision_id.high);
    CHECK(third.supersedes_decision_id.low == second.decision_id.low);

    CHECK(sentience_adapter_request_cancel(handle, first.decision_id) ==
          SENTIENCE_STATUS_OK);
    SentienceAdapterFeedback late_completion = make_feedback(
        first.decision_id, SENTIENCE_FEEDBACK_COMPLETED);
    CHECK(sentience_adapter_feedback(handle, &late_completion) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_feedback(handle, &late_completion) ==
          SENTIENCE_STATUS_DUPLICATE_FEEDBACK);
    CHECK(sentience_adapter_request_cancel(handle, first.decision_id) ==
          SENTIENCE_STATUS_INVALID_TRANSITION);

    SentienceAdapterFeedback out_of_order = make_feedback(
        second.decision_id, SENTIENCE_FEEDBACK_FAILED);
    CHECK(sentience_adapter_feedback(handle, &out_of_order) == SENTIENCE_STATUS_OK);
    out_of_order = make_feedback(third.decision_id, SENTIENCE_FEEDBACK_ACCEPTED);
    CHECK(sentience_adapter_feedback(handle, &out_of_order) == SENTIENCE_STATUS_OK);
    out_of_order = make_feedback(third.decision_id, SENTIENCE_FEEDBACK_INTERRUPTED);
    CHECK(sentience_adapter_feedback(handle, &out_of_order) == SENTIENCE_STATUS_OK);
    out_of_order = make_feedback(second.decision_id, SENTIENCE_FEEDBACK_FAILED);
    CHECK(sentience_adapter_feedback(handle, &out_of_order) ==
          SENTIENCE_STATUS_DUPLICATE_FEEDBACK);

    observation = make_observation(4);
    observation.has_caused_by_decision = 1;
    observation.caused_by_decision = third.decision_id;
    CHECK(sentience_adapter_observe(handle, &observation) == SENTIENCE_STATUS_OK);
    SentienceAdapterDecision rejected = make_decision_output();
    CHECK(sentience_adapter_decide(handle, &rejected) == SENTIENCE_STATUS_OK);
    SentienceAdapterFeedback invalid = make_feedback(rejected.decision_id, UINT32_MAX);
    CHECK(sentience_adapter_feedback(handle, &invalid) ==
          SENTIENCE_STATUS_INVALID_ARGUMENT);
    invalid = make_feedback(rejected.decision_id, SENTIENCE_FEEDBACK_REJECTED);
    CHECK(sentience_adapter_feedback(handle, &invalid) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_feedback(handle, &invalid) ==
          SENTIENCE_STATUS_DUPLICATE_FEEDBACK);

    SentienceAdapterFeedback unknown = make_feedback(
        (SentienceDecisionId){UINT64_MAX, UINT64_MAX},
        SENTIENCE_FEEDBACK_INTERRUPTED);
    CHECK(sentience_adapter_feedback(handle, &unknown) ==
          SENTIENCE_STATUS_UNKNOWN_DECISION);

    CHECK(sentience_adapter_destroy(&handle) == SENTIENCE_STATUS_OK);
    CHECK(handle == NULL);
    return 0;
}

static int test_save_load_round_trip(void) {
    SentienceAdapterConfig config = make_config();
    SentienceAdapterHandle *original = NULL;
    CHECK(sentience_adapter_create(&config, &original) == SENTIENCE_STATUS_OK);

    SentienceCellInput cells[3];
    memset(cells, 0, sizeof(cells));
    cells[0].tile_type = SENTIENCE_TILE_SIGN;
    cells[0].has_sign_claim = 1;
    cells[0].sign_kind = SENTIENCE_TILE_GOAL;
    cells[0].sign_x = 3;
    cells[0].sign_y = 0;
    cells[0].sign_source_id = 7;
    cells[1].x = 1;
    cells[1].tile_type = SENTIENCE_TILE_EMPTY;
    cells[1].sign_source_id = -1;
    cells[2].x = 2;
    cells[2].tile_type = SENTIENCE_TILE_GOAL;
    cells[2].sign_source_id = -1;

    SentienceAdapterObservation observation = make_observation(1);
    observation.world.energy = 72.0f;
    observation.world.has_goal = 1;
    observation.world.goal_x = 2;
    observation.world.visible_cells = cells;
    observation.world.visible_cell_count = 3;
    CHECK(sentience_adapter_observe(original, &observation) == SENTIENCE_STATUS_OK);

    SentienceAdapterDecision first = make_decision_output();
    CHECK(sentience_adapter_decide(original, &first) == SENTIENCE_STATUS_OK);
    SentienceAdapterFeedback accepted = make_feedback(
        first.decision_id, SENTIENCE_FEEDBACK_ACCEPTED);
    CHECK(sentience_adapter_feedback(original, &accepted) == SENTIENCE_STATUS_OK);

    uint64_t required = 0;
    CHECK(sentience_adapter_save(original, NULL, 0, &required) ==
          SENTIENCE_STATUS_BUFFER_TOO_SMALL);
    CHECK(required > 0);
    uint8_t *state = (uint8_t *)malloc((size_t)required);
    CHECK(state != NULL);
    CHECK(sentience_adapter_save(original, state, required - 1, &required) ==
          SENTIENCE_STATUS_BUFFER_TOO_SMALL);
    CHECK(sentience_adapter_save(original, state, required, &required) ==
          SENTIENCE_STATUS_OK);

    SentienceAdapterHandle *restored = NULL;
    state[required - 1] ^= 0x80;
    CHECK(sentience_adapter_load(state, required, &restored) ==
          SENTIENCE_STATUS_CORRUPT_STATE);
    CHECK(restored == NULL);
    state[required - 1] ^= 0x80;
    CHECK(sentience_adapter_load(state, required, &restored) == SENTIENCE_STATUS_OK);

    uint64_t restored_size = 0;
    CHECK(sentience_adapter_save(restored, NULL, 0, &restored_size) ==
          SENTIENCE_STATUS_BUFFER_TOO_SMALL);
    CHECK(restored_size == required);
    uint8_t *restored_state = (uint8_t *)malloc((size_t)restored_size);
    CHECK(restored_state != NULL);
    CHECK(sentience_adapter_save(restored, restored_state, restored_size, &restored_size) ==
          SENTIENCE_STATUS_OK);
    CHECK(memcmp(state, restored_state, (size_t)required) == 0);

    SentienceAdapterObservation next = make_observation(2);
    next.world.energy = 68.0f;
    next.world.last_action_event = SENTIENCE_EVENT_BLOCKED;
    next.has_caused_by_decision = 1;
    next.caused_by_decision = first.decision_id;
    CHECK(sentience_adapter_observe(original, &next) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_observe(restored, &next) == SENTIENCE_STATUS_OK);
    SentienceAdapterDecision next_original = make_decision_output();
    SentienceAdapterDecision next_restored = make_decision_output();
    CHECK(sentience_adapter_decide(original, &next_original) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_decide(restored, &next_restored) == SENTIENCE_STATUS_OK);
    CHECK(next_original.command.action == next_restored.command.action);
    CHECK(next_original.command.target_x == next_restored.command.target_x);
    CHECK(next_original.command.target_y == next_restored.command.target_y);
    CHECK(next_original.command.confidence == next_restored.command.confidence);
    CHECK(next_original.command.stress == next_restored.command.stress);
    CHECK(next_original.command.uncertainty == next_restored.command.uncertainty);

    free(restored_state);
    free(state);
    CHECK(sentience_adapter_destroy(&original) == SENTIENCE_STATUS_OK);
    CHECK(sentience_adapter_destroy(&restored) == SENTIENCE_STATUS_OK);
    return 0;
}

typedef struct ThreadArgs {
    uint64_t seed;
    int failed;
} ThreadArgs;

static void *run_independent_handle(void *raw_args) {
    ThreadArgs *args = (ThreadArgs *)raw_args;
    SentienceAdapterConfig config = make_config();
    config.seed = args->seed;
    SentienceAdapterHandle *handle = NULL;
    if (sentience_adapter_create(&config, &handle) != SENTIENCE_STATUS_OK) {
        args->failed = 1;
        return NULL;
    }

    SentienceDecisionId previous = {0, 0};
    for (uint64_t sequence = 1; sequence <= 64; ++sequence) {
        SentienceAdapterObservation observation = make_observation(sequence);
        if (sequence > 1) {
            observation.has_caused_by_decision = 1;
            observation.caused_by_decision = previous;
        }
        if (sentience_adapter_observe(handle, &observation) != SENTIENCE_STATUS_OK) {
            args->failed = 1;
            break;
        }
        SentienceAdapterDecision decision = make_decision_output();
        if (sentience_adapter_decide(handle, &decision) != SENTIENCE_STATUS_OK) {
            args->failed = 1;
            break;
        }
        previous = decision.decision_id;
        SentienceAdapterFeedback feedback = make_feedback(
            decision.decision_id, SENTIENCE_FEEDBACK_COMPLETED);
        if (sentience_adapter_feedback(handle, &feedback) != SENTIENCE_STATUS_OK) {
            args->failed = 1;
            break;
        }
    }
    if (sentience_adapter_destroy(&handle) != SENTIENCE_STATUS_OK || handle != NULL) {
        args->failed = 1;
    }
    return NULL;
}

static int test_concurrent_handles_and_repeated_lifecycle(void) {
    enum { THREAD_COUNT = 4, LIFECYCLE_COUNT = 256 };
    pthread_t threads[THREAD_COUNT];
    ThreadArgs args[THREAD_COUNT];
    for (int i = 0; i < THREAD_COUNT; ++i) {
        args[i].seed = (uint64_t)(100 + i);
        args[i].failed = 0;
        CHECK(pthread_create(&threads[i], NULL, run_independent_handle, &args[i]) == 0);
    }
    for (int i = 0; i < THREAD_COUNT; ++i) {
        CHECK(pthread_join(threads[i], NULL) == 0);
        CHECK(args[i].failed == 0);
    }

    SentienceAdapterConfig config = make_config();
    for (int i = 0; i < LIFECYCLE_COUNT; ++i) {
        SentienceAdapterHandle *handle = NULL;
        CHECK(sentience_adapter_create(&config, &handle) == SENTIENCE_STATUS_OK);
        CHECK(sentience_adapter_destroy(&handle) == SENTIENCE_STATUS_OK);
        CHECK(handle == NULL);
    }
    return 0;
}

static int test_legacy_c_api_compatibility(void) {
    SentienceBudgetConfig budget = sentience_default_config();
    SentienceBrainHandle *brain = sentience_brain_create(5, 100.0f, &budget);
    CHECK(brain != NULL);

    SentienceObservationInput observation;
    memset(&observation, 0, sizeof(observation));
    observation.step = 1;
    observation.energy = 100.0f;
    observation.max_energy = 100.0f;
    SentienceCommandOutput command;
    memset(&command, 0, sizeof(command));
    sentience_brain_step(brain, &observation, &command);
    CHECK(command.action <= SENTIENCE_ACTION_INTERACT);
    sentience_brain_destroy(brain);
    return 0;
}

int main(void) {
    CHECK(sentience_adapter_get_abi_version() ==
          ((SENTIENCE_ADAPTER_ABI_MAJOR << 16) | SENTIENCE_ADAPTER_ABI_MINOR));
    CHECK(test_lifecycle_and_feedback() == 0);
    CHECK(test_independent_handles_and_decision_ids() == 0);
    CHECK(test_concurrent_decisions_and_out_of_order_feedback() == 0);
    CHECK(test_save_load_round_trip() == 0);
    CHECK(test_concurrent_handles_and_repeated_lifecycle() == 0);
    CHECK(test_legacy_c_api_compatibility() == 0);
    puts("Universal adapter C consumer checks passed.");
    return 0;
}
