#pragma once

#include "godot_cpp/classes/ref_counted.hpp"
#include "godot_cpp/variant/dictionary.hpp"

#include "sentience_c_api.h"

class SentienceNpcAdapter : public godot::RefCounted
{
    GDCLASS(SentienceNpcAdapter, godot::RefCounted)

public:
    ~SentienceNpcAdapter() override;

    int32_t initialize(int64_t seed, double max_energy, bool lite_mode);
    int32_t observe(const godot::Dictionary& data);
    godot::Dictionary decide();
    int32_t request_cancel(int64_t decision_high, int64_t decision_low);
    int32_t report_feedback(
        int64_t decision_high,
        int64_t decision_low,
        int32_t feedback_status);
    godot::Dictionary save_state() const;
    int32_t restore_state(const godot::Dictionary& state);
    void close();
    bool is_available() const;

protected:
    static void _bind_methods();

private:
    SentienceAdapterHandle* handle_ = nullptr;
};
