#pragma once

#include "../../../../../sentience/core/native/include/sentience_c_api.h"

namespace sentience_godot {

class SentienceNativeAgentWrapper {
public:
    SentienceNativeAgentWrapper(uint64_t seed, float max_energy, bool lite_mode) {
        SentienceBudgetConfig cfg = sentience_default_config();
        cfg.lite_mode = lite_mode ? 1 : 0;
        handle_ = sentience_brain_create(seed, max_energy, &cfg);
    }

    ~SentienceNativeAgentWrapper() {
        if (handle_) {
            sentience_brain_destroy(handle_);
            handle_ = nullptr;
        }
    }

    SentienceCommandOutput step(const SentienceObservationInput& obs, bool use_cached_fast) {
        SentienceCommandOutput out{};
        if (!handle_) return out;
        if (use_cached_fast) {
            sentience_brain_step_cached_fast(handle_, &obs, &out);
        } else {
            sentience_brain_step(handle_, &obs, &out);
        }
        return out;
    }

    void reset(float max_energy, bool preserve_sources) {
        if (handle_) {
            sentience_brain_reset_episode(handle_, max_energy, preserve_sources ? 1 : 0);
        }
    }

private:
    SentienceBrainHandle* handle_ = nullptr;
};

} // namespace sentience_godot
