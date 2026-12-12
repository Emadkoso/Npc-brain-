#include "sentience_npc_adapter.h"

#include <cmath>
#include <limits>
#include <new>
#include <vector>

#include "godot_cpp/core/class_db.hpp"
#include "godot_cpp/variant/array.hpp"
#include "godot_cpp/variant/packed_byte_array.hpp"

using namespace godot;

namespace {

bool read_integer(
    const Dictionary& data,
    const StringName& key,
    int64_t fallback,
    int64_t& output,
    bool required = false)
{
    if (!data.has(key)) {
        output = fallback;
        return !required;
    }
    const Variant value = data.get(key, fallback);
    if (value.get_type() != Variant::INT) return false;
    output = static_cast<int64_t>(value);
    return true;
}

bool read_boolean(
    const Dictionary& data,
    const StringName& key,
    bool fallback,
    bool& output)
{
    if (!data.has(key)) {
        output = fallback;
        return true;
    }
    const Variant value = data.get(key, fallback);
    if (value.get_type() != Variant::BOOL) return false;
    output = static_cast<bool>(value);
    return true;
}

bool read_number(
    const Dictionary& data,
    const StringName& key,
    double fallback,
    double& output,
    bool required = false)
{
    if (!data.has(key)) {
        output = fallback;
        return !required;
    }
    const Variant value = data.get(key, fallback);
    if (value.get_type() != Variant::INT && value.get_type() != Variant::FLOAT)
        return false;
    output = static_cast<double>(value);
    return std::isfinite(output);
}

bool read_int32(
    const Dictionary& data,
    const StringName& key,
    int32_t fallback,
    int32_t& output,
    bool required = false)
{
    int64_t value = 0;
    if (!read_integer(data, key, fallback, value, required) ||
        value < std::numeric_limits<int32_t>::min() ||
        value > std::numeric_limits<int32_t>::max())
        return false;
    output = static_cast<int32_t>(value);
    return true;
}

}

void SentienceNpcAdapter::_bind_methods()
{
    ClassDB::bind_method(D_METHOD("initialize", "seed", "max_energy", "lite_mode"),
        &SentienceNpcAdapter::initialize);
    ClassDB::bind_method(D_METHOD("observe", "observation"),
        &SentienceNpcAdapter::observe);
    ClassDB::bind_method(D_METHOD("decide"), &SentienceNpcAdapter::decide);
    ClassDB::bind_method(D_METHOD("request_cancel", "decision_high", "decision_low"),
        &SentienceNpcAdapter::request_cancel);
    ClassDB::bind_method(D_METHOD("report_feedback", "decision_high", "decision_low", "status"),
        &SentienceNpcAdapter::report_feedback);
    ClassDB::bind_method(D_METHOD("save_state"), &SentienceNpcAdapter::save_state);
    ClassDB::bind_method(D_METHOD("restore_state", "state"),
        &SentienceNpcAdapter::restore_state);
    ClassDB::bind_method(D_METHOD("close"), &SentienceNpcAdapter::close);
    ClassDB::bind_method(D_METHOD("is_available"), &SentienceNpcAdapter::is_available);
}

SentienceNpcAdapter::~SentienceNpcAdapter()
{
    close();
}

int32_t SentienceNpcAdapter::initialize(int64_t seed, double max_energy, bool lite_mode)
{
    close();
    SentienceAdapterConfig config{};
    config.struct_size = sizeof(config);
    config.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
    config.seed = static_cast<uint64_t>(seed);
    config.max_energy = static_cast<float>(max_energy);
    config.budget = sentience_default_config();
    config.budget.lite_mode = lite_mode ? 1 : 0;
    return static_cast<int32_t>(sentience_adapter_create(&config, &handle_));
}

int32_t SentienceNpcAdapter::observe(const Dictionary& data)
{
    if (!handle_) return SENTIENCE_STATUS_INVALID_STATE;
    int64_t sequence = 0;
    if (!read_integer(data, "sequence", 0, sequence, true) || sequence <= 0)
        return SENTIENCE_STATUS_INVALID_ARGUMENT;

    std::vector<SentienceCellInput> cells;
    if (data.has("cells")) {
        const Variant raw_cells = data.get("cells", Array());
        if (raw_cells.get_type() != Variant::ARRAY)
            return SENTIENCE_STATUS_INVALID_ARGUMENT;
        const Array input_cells = raw_cells;
        if (input_cells.size() > 65536) return SENTIENCE_STATUS_INVALID_ARGUMENT;
        try {
            cells.resize(static_cast<size_t>(input_cells.size()));
        } catch (const std::bad_alloc&) {
            return SENTIENCE_STATUS_ALLOCATION_FAILURE;
        }
        for (int64_t i = 0; i < input_cells.size(); ++i) {
            const Variant raw_item = input_cells[i];
            if (raw_item.get_type() != Variant::DICTIONARY)
                return SENTIENCE_STATUS_INVALID_ARGUMENT;
            const Dictionary item = raw_item;
            SentienceCellInput& cell = cells[static_cast<size_t>(i)];
            int32_t tile_type = 0;
            int32_t overlay = 0;
            int32_t sign_kind = 0;
            bool has_sign = false;
            bool relay_active = false;
            bool gate_open = false;
            int64_t sign_source = -1;
            double hazard_damage = 0.0;
            if (!read_int32(item, "x", 0, cell.x, true) ||
                !read_int32(item, "y", 0, cell.y, true) ||
                !read_int32(item, "tile_type", 0, tile_type, true) ||
                tile_type < SENTIENCE_TILE_EMPTY || tile_type > SENTIENCE_TILE_UNKNOWN ||
                !read_int32(item, "overlay", 0, overlay) ||
                overlay < SENTIENCE_OVERLAY_NONE || overlay > SENTIENCE_OVERLAY_TRAP ||
                !read_boolean(item, "has_sign_claim", false, has_sign) ||
                !read_int32(item, "sign_kind", 0, sign_kind) ||
                sign_kind < SENTIENCE_TILE_EMPTY || sign_kind > SENTIENCE_TILE_UNKNOWN ||
                !read_integer(item, "sign_source_id", -1, sign_source) ||
                sign_source < -1 || sign_source > 4095 ||
                !read_number(item, "hazard_damage", 0.0, hazard_damage) ||
                hazard_damage < 0.0 ||
                !read_boolean(item, "relay_active", false, relay_active) ||
                !read_boolean(item, "gate_open", false, gate_open))
                return SENTIENCE_STATUS_INVALID_ARGUMENT;
            cell.tile_type = static_cast<uint8_t>(tile_type);
            cell.overlay = static_cast<uint8_t>(overlay);
            cell.has_sign_claim = has_sign ? 1 : 0;
            cell.sign_kind = static_cast<uint8_t>(sign_kind);
            cell.sign_source_id = static_cast<int32_t>(sign_source);
            cell.hazard_damage = static_cast<float>(hazard_damage);
            cell.relay_active = relay_active ? 1 : 0;
            cell.gate_open = gate_open ? 1 : 0;
            if (!read_int32(item, "sign_x", 0, cell.sign_x) ||
                !read_int32(item, "sign_y", 0, cell.sign_y))
                return SENTIENCE_STATUS_INVALID_ARGUMENT;
        }
    }

    bool has_cause = false;
    bool has_goal = false;
    bool has_key = false;
    bool goal_reached = false;
    int64_t cause_high = 0;
    int64_t cause_low = 0;
    int32_t step = 0, pos_x = 0, pos_y = 0, goal_x = 0, goal_y = 0;
    int32_t action_event = 0;
    double energy = 0.0, max_energy = 0.0, last_damage = 0.0;
    if (!read_boolean(data, "has_cause", false, has_cause) ||
        !read_integer(data, "cause_high", 0, cause_high) ||
        !read_integer(data, "cause_low", 0, cause_low) ||
        !read_int32(data, "step", 0, step) ||
        !read_int32(data, "x", 0, pos_x) ||
        !read_int32(data, "y", 0, pos_y) ||
        !read_number(data, "energy", 0.0, energy, true) ||
        !read_number(data, "max_energy", 0.0, max_energy, true) ||
        !read_int32(data, "goal_x", 0, goal_x) ||
        !read_int32(data, "goal_y", 0, goal_y) ||
        !read_boolean(data, "has_goal", false, has_goal) ||
        !read_boolean(data, "has_key", false, has_key) ||
        !read_boolean(data, "goal_reached", false, goal_reached) ||
        !read_int32(data, "last_action_event", 0, action_event) ||
        action_event < SENTIENCE_EVENT_NONE ||
        action_event > SENTIENCE_EVENT_GOAL_REACHED ||
        !read_number(data, "last_damage", 0.0, last_damage) ||
        energy < 0.0 || max_energy <= 0.0 || last_damage < 0.0)
        return SENTIENCE_STATUS_INVALID_ARGUMENT;

    SentienceAdapterObservation observation{};
    observation.struct_size = sizeof(observation);
    observation.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
    observation.observation_sequence = static_cast<uint64_t>(sequence);
    observation.has_caused_by_decision = has_cause ? 1 : 0;
    observation.caused_by_decision.high = static_cast<uint64_t>(cause_high);
    observation.caused_by_decision.low = static_cast<uint64_t>(cause_low);

    SentienceObservationInput& world = observation.world;
    world.step = step;
    world.pos_x = pos_x;
    world.pos_y = pos_y;
    world.energy = static_cast<float>(energy);
    world.max_energy = static_cast<float>(max_energy);
    world.goal_x = goal_x;
    world.goal_y = goal_y;
    world.has_goal = has_goal ? 1 : 0;
    world.has_key = has_key ? 1 : 0;
    world.goal_reached = goal_reached ? 1 : 0;
    world.last_action_event = static_cast<uint8_t>(action_event);
    world.last_damage = static_cast<float>(last_damage);
    world.visible_cell_count = static_cast<int32_t>(cells.size());
    world.visible_cells = cells.empty() ? nullptr : cells.data();
    return static_cast<int32_t>(sentience_adapter_observe(handle_, &observation));
}

Dictionary SentienceNpcAdapter::decide()
{
    Dictionary result;
    if (!handle_) {
        result["status"] = SENTIENCE_STATUS_INVALID_STATE;
        return result;
    }

    SentienceAdapterDecision decision{};
    decision.struct_size = sizeof(decision);
    decision.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
    const SentienceStatus status = sentience_adapter_decide(handle_, &decision);
    result["status"] = static_cast<int32_t>(status);
    if (status != SENTIENCE_STATUS_OK) return result;

    result["decision_high"] = static_cast<int64_t>(decision.decision_id.high);
    result["decision_low"] = static_cast<int64_t>(decision.decision_id.low);
    result["observation_sequence"] = static_cast<int64_t>(decision.observation_sequence);
    result["has_superseded_decision"] = decision.has_superseded_decision != 0;
    result["supersedes_high"] = static_cast<int64_t>(decision.supersedes_decision_id.high);
    result["supersedes_low"] = static_cast<int64_t>(decision.supersedes_decision_id.low);
    result["action"] = decision.command.action;
    result["target_x"] = decision.command.target_x;
    result["target_y"] = decision.command.target_y;
    result["has_target"] = decision.command.has_target != 0;
    result["confidence"] = decision.command.confidence;
    result["stress"] = decision.command.stress;
    result["uncertainty"] = decision.command.uncertainty;
    return result;
}

int32_t SentienceNpcAdapter::request_cancel(int64_t decision_high, int64_t decision_low)
{
    if (!handle_) return SENTIENCE_STATUS_INVALID_STATE;
    SentienceDecisionId id{};
    id.high = static_cast<uint64_t>(decision_high);
    id.low = static_cast<uint64_t>(decision_low);
    return static_cast<int32_t>(sentience_adapter_request_cancel(handle_, id));
}

int32_t SentienceNpcAdapter::report_feedback(
    int64_t decision_high,
    int64_t decision_low,
    int32_t feedback_status)
{
    if (!handle_) return SENTIENCE_STATUS_INVALID_STATE;
    SentienceAdapterFeedback feedback{};
    feedback.struct_size = sizeof(feedback);
    feedback.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
    feedback.decision_id.high = static_cast<uint64_t>(decision_high);
    feedback.decision_id.low = static_cast<uint64_t>(decision_low);
    feedback.status = static_cast<uint32_t>(feedback_status);
    return static_cast<int32_t>(sentience_adapter_feedback(handle_, &feedback));
}

Dictionary SentienceNpcAdapter::save_state() const
{
    Dictionary result;
    if (!handle_) {
        result["status"] = SENTIENCE_STATUS_INVALID_STATE;
        result["state"] = PackedByteArray();
        return result;
    }

    uint64_t required = 0;
    SentienceStatus status = sentience_adapter_save(handle_, nullptr, 0, &required);
    if (status != SENTIENCE_STATUS_BUFFER_TOO_SMALL || required == 0 ||
        required > static_cast<uint64_t>(std::numeric_limits<int64_t>::max())) {
        result["status"] = status == SENTIENCE_STATUS_BUFFER_TOO_SMALL
            ? SENTIENCE_STATUS_INVALID_ARGUMENT
            : status;
        result["state"] = PackedByteArray();
        return result;
    }

    PackedByteArray state;
    if (state.resize(static_cast<int64_t>(required)) != OK) {
        result["status"] = SENTIENCE_STATUS_ALLOCATION_FAILURE;
        result["state"] = PackedByteArray();
        return result;
    }
    status = sentience_adapter_save(handle_, state.ptrw(), required, &required);
    if (status != SENTIENCE_STATUS_OK) state.clear();
    result["status"] = status;
    result["state"] = state;
    return result;
}

int32_t SentienceNpcAdapter::restore_state(const Dictionary& state_data)
{
    if (!state_data.has("state")) return SENTIENCE_STATUS_INVALID_ARGUMENT;
    const Variant raw_state = state_data.get("state", PackedByteArray());
    if (raw_state.get_type() != Variant::PACKED_BYTE_ARRAY)
        return SENTIENCE_STATUS_INVALID_ARGUMENT;
    const PackedByteArray state = raw_state;
    if (state.is_empty()) return SENTIENCE_STATUS_INVALID_ARGUMENT;
    SentienceAdapterHandle* restored = nullptr;
    const SentienceStatus status = sentience_adapter_load(
        state.ptr(), static_cast<uint64_t>(state.size()), &restored);
    if (status != SENTIENCE_STATUS_OK) return static_cast<int32_t>(status);
    close();
    handle_ = restored;
    return SENTIENCE_STATUS_OK;
}

void SentienceNpcAdapter::close()
{
    if (handle_) sentience_adapter_destroy(&handle_);
}

bool SentienceNpcAdapter::is_available() const
{
    return handle_ != nullptr;
}
