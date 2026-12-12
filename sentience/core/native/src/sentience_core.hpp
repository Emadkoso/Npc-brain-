#pragma once

#include "../include/sentience_c_api.h"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace sentience {

inline uint64_t pack_coord(int32_t x, int32_t y) noexcept {
    return (static_cast<uint64_t>(static_cast<uint32_t>(x)) << 32) |
           static_cast<uint64_t>(static_cast<uint32_t>(y));
}

inline void unpack_coord(uint64_t k, int32_t& x, int32_t& y) noexcept {
    x = static_cast<int32_t>(static_cast<uint32_t>(k >> 32));
    y = static_cast<int32_t>(static_cast<uint32_t>(k & 0xFFFFFFFFULL));
}

inline uint64_t hash_u64(uint64_t x) noexcept {
    x ^= x >> 33;
    x *= 0xff51afd7ed558ccdULL;
    x ^= x >> 33;
    x *= 0xc4ceb9fe1a85ec53ULL;
    x ^= x >> 33;
    return x;
}

/* Deterministic SplitMix64 PRNG */
struct DeterministicRng {
    uint64_t state;
    explicit DeterministicRng(uint64_t seed = 0) noexcept : state(seed ? seed : 0x9e3779b97f4a7c15ULL) {}
    uint64_t next_u64() noexcept {
        uint64_t z = (state += 0x9e3779b97f4a7c15ULL);
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
        z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
        return z ^ (z >> 31);
    }
    int32_t next_index(int32_t n) noexcept {
        return n > 0 ? static_cast<int32_t>(next_u64() % static_cast<uint64_t>(n)) : 0;
    }
};

/* Flat open-addressing hash map for coordinate-keyed data (zero per-node heap allocs) */
template <typename V>
class FlatCoordMap {
public:
    static constexpr uint64_t EMPTY_KEY = 0x7FFFFFFF7FFFFFFFULL;

    struct Entry {
        uint64_t key = EMPTY_KEY;
        V value{};
    };

    explicit FlatCoordMap(size_t initial_cap = 256) {
        rehash(initial_cap);
    }

    void clear() noexcept {
        for (auto& e : table_) e.key = EMPTY_KEY;
        size_ = 0;
    }

    size_t size() const noexcept { return size_; }
    bool empty() const noexcept { return size_ == 0; }
    size_t capacity() const noexcept { return table_.size(); }

    V* find(uint64_t key) noexcept {
        if (key == EMPTY_KEY) return nullptr;
        size_t mask = table_.size() - 1;
        size_t idx = static_cast<size_t>(hash_u64(key)) & mask;
        while (true) {
            uint64_t k = table_[idx].key;
            if (k == key) return &table_[idx].value;
            if (k == EMPTY_KEY) return nullptr;
            idx = (idx + 1) & mask;
        }
    }

    const V* find(uint64_t key) const noexcept {
        if (key == EMPTY_KEY) return nullptr;
        size_t mask = table_.size() - 1;
        size_t idx = static_cast<size_t>(hash_u64(key)) & mask;
        while (true) {
            uint64_t k = table_[idx].key;
            if (k == key) return &table_[idx].value;
            if (k == EMPTY_KEY) return nullptr;
            idx = (idx + 1) & mask;
        }
    }

    V& upsert(uint64_t key, bool* out_inserted = nullptr) {
        if ((size_ + 1) * 10 >= table_.size() * 7) {
            rehash(table_.size() * 2);
        }
        size_t mask = table_.size() - 1;
        size_t idx = static_cast<size_t>(hash_u64(key)) & mask;
        while (true) {
            uint64_t k = table_[idx].key;
            if (k == key) {
                if (out_inserted) *out_inserted = false;
                return table_[idx].value;
            }
            if (k == EMPTY_KEY) {
                table_[idx].key = key;
                table_[idx].value = V{};
                ++size_;
                if (out_inserted) *out_inserted = true;
                return table_[idx].value;
            }
            idx = (idx + 1) & mask;
        }
    }

    template <typename Fn>
    void for_each(Fn&& fn) const {
        for (const auto& e : table_) {
            if (e.key != EMPTY_KEY) fn(e.key, e.value);
        }
    }

    template <typename Fn>
    void for_each_mut(Fn&& fn) {
        for (auto& e : table_) {
            if (e.key != EMPTY_KEY) fn(e.key, e.value);
        }
    }

    size_t memory_bytes() const noexcept {
        return table_.capacity() * sizeof(Entry);
    }

    void rehash(size_t new_cap) {
        size_t cap = 64;
        while (cap < new_cap) cap <<= 1;
        std::vector<Entry> old = std::move(table_);
        table_.assign(cap, Entry{});
        size_ = 0;
        size_t mask = cap - 1;
        for (auto& e : old) {
            if (e.key != EMPTY_KEY) {
                size_t idx = static_cast<size_t>(hash_u64(e.key)) & mask;
                while (table_[idx].key != EMPTY_KEY) idx = (idx + 1) & mask;
                table_[idx].key = e.key;
                table_[idx].value = std::move(e.value);
                ++size_;
            }
        }
    }

private:
    std::vector<Entry> table_;
    size_t size_ = 0;
};

struct BeliefCell {
    int32_t x = 0;
    int32_t y = 0;
    uint8_t tile_type = SENTIENCE_TILE_EMPTY;
    uint8_t overlay = SENTIENCE_OVERLAY_NONE;
    uint8_t source_type = 0; /* 0=direct, 1=sign */
    uint8_t gate_open = 0;
    uint8_t relay_active = 0;
    int32_t sign_source_id = -1;
    int32_t first_seen_step = 0;
    int32_t last_seen_step = 0;
    float   confidence = 1.0f;
    float   observed_damage = 0.0f;
};

struct SourceTrust {
    float trust_score = 0.35f;
    int32_t claims_made = 0;
    int32_t claims_supported = 0;
    int32_t claims_contradicted = 0;
};

class BeliefStore {
public:
    explicit BeliefStore(const SentienceBudgetConfig& budget);

    void reset_episode(bool preserve_sources);
    void update_from_observation(int32_t step, const SentienceCellInput* cells, int32_t count,
                                 int32_t* out_contradictions, int32_t* out_source_contradictions);
    bool is_passable(int32_t x, int32_t y, bool has_key) const noexcept;
    const BeliefCell* get(int32_t x, int32_t y) const noexcept;
    void lower_confidence(int32_t x, int32_t y, float factor) noexcept;
    void consolidate(int32_t goal_x, int32_t goal_y, bool has_goal, float keep_ratio);
    float memory_pressure() const noexcept;
    float get_source_trust(int32_t source_id) const noexcept;
    void contradict_source(int32_t source_id) noexcept;
    void support_source(int32_t source_id) noexcept;

    bool boundary_changed = false;
    FlatCoordMap<BeliefCell> cells;

private:
    friend class BrainInstance;
    SentienceBudgetConfig budget_;
    std::vector<SourceTrust> sources_; /* indexed by small source_id, fallback if >= size */
    struct ConsolidateItem {
        uint64_t key;
        float score;
        BeliefCell cell;
    };
    std::vector<ConsolidateItem> consolidate_scratch_;
    SourceTrust& ensure_source(int32_t source_id);
};

class HomeostasisController {
public:
    explicit HomeostasisController(float max_energy = 100.0f) noexcept;
    void reset(float max_energy) noexcept;
    void update(float energy, uint8_t last_event, float last_damage,
                float belief_ratio, float unknown_ratio, float goal_progress,
                float prediction_error) noexcept;
    float hazard_multiplier(float documented_hazard_damage) const noexcept;
    bool needs_consolidation() const noexcept { return memory_pressure > 0.8f; }
    int32_t recommended_blacklist_ttl(int32_t base_ttl = 5) const noexcept {
        return stress > 0.8f ? base_ttl * 2 : base_ttl;
    }

    float energy = 100.0f;
    float max_energy = 100.0f;
    float stress = 0.0f;
    float confidence = 0.7f;
    float uncertainty = 0.5f;
    float memory_pressure = 0.0f;
    float goal_progress = 0.0f;
};

class AntiStuckMonitor {
public:
    AntiStuckMonitor() noexcept { reset(); }
    void reset() noexcept;
    void record_step(int32_t step, int32_t x, int32_t y, bool blocked, int32_t blacklist_ttl) noexcept;
    bool is_blacklisted(int32_t x, int32_t y, int32_t step) const noexcept;
    bool is_stuck() const noexcept { return stuck_flag_; }

private:
    friend class BrainInstance;
    static constexpr int32_t HISTORY_CAP = 8;
    static constexpr int32_t BLACKLIST_CAP = 16;
    uint64_t pos_history_[HISTORY_CAP]{};
    int32_t pos_head_ = 0;
    int32_t pos_count_ = 0;
    int32_t consecutive_blocks_ = 0;
    bool stuck_flag_ = false;
    struct BlacklistEntry {
        uint64_t key = 0;
        int32_t expires_step = -1;
    };
    BlacklistEntry blacklist_[BLACKLIST_CAP]{};
};

struct PredictionState {
    bool valid = false;
    int32_t step = 0;
    uint8_t action = SENTIENCE_ACTION_WAIT;
    int32_t curr_x = 0;
    int32_t curr_y = 0;
    int32_t exp_x = 0;
    int32_t exp_y = 0;
    bool exp_passable = true;
    float exp_damage = 0.0f;
    int32_t used_source_id = -1;
};

/* Generation-stamped zero-alloc A* / BFS Navigator */
class Navigator {
public:
    struct Coord {
        int32_t x;
        int32_t y;
    };

    explicit Navigator(const SentienceBudgetConfig& budget);
    void reset_episode() noexcept;

    struct PlanOutput {
        bool found = false;
        bool replanned = false;
        bool info_loss = false;
        uint8_t algorithm = SENTIENCE_ALGO_ASTAR;
        int32_t nodes_expanded = 0;
        int32_t next_x = 0;
        int32_t next_y = 0;
        bool has_next = false;
    };

    PlanOutput plan(
        int32_t start_x, int32_t start_y,
        int32_t goal_x, int32_t goal_y,
        const BeliefStore& beliefs,
        int32_t step,
        bool has_key,
        float hazard_multiplier,
        const AntiStuckMonitor& anti_stuck,
        bool force_replan
    );

    PlanOutput find_frontier_bfs(
        int32_t start_x, int32_t start_y,
        const BeliefStore& beliefs,
        int32_t step,
        bool has_key,
        const AntiStuckMonitor& anti_stuck
    );

    bool try_cached_fast(
        int32_t pos_x, int32_t pos_y,
        const BeliefStore& beliefs,
        int32_t step,
        bool has_key,
        const AntiStuckMonitor& anti_stuck,
        int32_t& out_next_x, int32_t& out_next_y
    ) noexcept;

    std::vector<Coord> cached_path;
    size_t cached_path_index = 0;
    int32_t cached_goal_x = 0;
    int32_t cached_goal_y = 0;
    bool has_cached_goal = false;
    int32_t last_plan_step = -999;
    int32_t replans_per_episode = 0;
    int32_t total_nodes_expanded = 0;

private:
    friend class BrainInstance;
    struct SearchSlot {
        uint64_t key = 0;
        uint32_t gen = 0;
        float g = 0.0f;
        uint64_t parent = 0;
        uint8_t closed = 0;
        uint8_t has_parent = 0;
    };

    struct HeapNode {
        float f;
        float g;
        uint64_t key;
        bool operator>(const HeapNode& o) const noexcept { return f > o.f; }
    };

    SentienceBudgetConfig budget_;
    std::vector<SearchSlot> slots_;
    uint32_t search_gen_ = 1;
    std::vector<HeapNode> open_heap_;
    std::vector<uint64_t> bfs_queue_;

    SearchSlot& get_slot(uint64_t key);
    const SearchSlot* peek_slot(uint64_t key) const noexcept;
    void next_search_gen();
    float cell_cost(int32_t x, int32_t y, const BeliefStore& beliefs,
                    float hazard_multiplier, const AntiStuckMonitor& anti_stuck,
                    int32_t step) const noexcept;
    void reconstruct_path(uint64_t start_key, uint64_t end_key);
};

class BrainInstance {
public:
    BrainInstance(uint64_t seed, float max_energy, const SentienceBudgetConfig& cfg);

    void reset_episode(float max_energy, uint8_t preserve_sources);
    bool serialize_state(std::vector<uint8_t>& out) const;
    bool deserialize_state(const uint8_t* data, size_t size);
    void observe(const SentienceObservationInput& obs, bool evaluate_prediction = true);
    void decide(const SentienceObservationInput& obs, SentienceCommandOutput& out_cmd);
    void step(const SentienceObservationInput& obs, SentienceCommandOutput& out_cmd);
    void step_cached_fast(const SentienceObservationInput& obs, SentienceCommandOutput& out_cmd);
    void invalidate_prediction() noexcept { last_pred_.valid = false; }
    void get_stats(SentienceBrainStats& out_stats) const noexcept;
    float get_source_trust(int32_t source_id) const noexcept;

private:
    SentienceBudgetConfig config_;
    DeterministicRng rng_;
    BeliefStore beliefs_;
    HomeostasisController homeostasis_;
    AntiStuckMonitor anti_stuck_;
    Navigator navigator_;
    float max_hazard_damage_observed_ = 5.0f;
    PredictionState last_pred_;

    int32_t total_ticks_ = 0;
    int32_t false_trust_count_ = 0;
    float last_energy_ = 100.0f;
    int32_t last_contradictions_ = 0;

    float compute_local_unknown_ratio(int32_t px, int32_t py, int32_t vis_count) const noexcept;
    void record_prediction(int32_t step, uint8_t action, int32_t px, int32_t py, int32_t nx, int32_t ny, bool has_key) noexcept;
};

} // namespace sentience
