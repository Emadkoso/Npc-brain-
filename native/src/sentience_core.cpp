#include "sentience_core.hpp"
#include <chrono>
#include <cstring>
#include <new>

namespace sentience {

static inline float clampf(float v, float lo, float hi) noexcept {
    return v < lo ? lo : (v > hi ? hi : v);
}

static inline uint8_t delta_to_action(int32_t dx, int32_t dy) noexcept {
    if (dx == 0 && dy == -1) return SENTIENCE_ACTION_MOVE_N;
    if (dx == 0 && dy == 1)  return SENTIENCE_ACTION_MOVE_S;
    if (dx == 1 && dy == 0)  return SENTIENCE_ACTION_MOVE_E;
    if (dx == -1 && dy == 0) return SENTIENCE_ACTION_MOVE_W;
    return SENTIENCE_ACTION_WAIT;
}

static constexpr int32_t DIRS[4][2] = {{0, -1}, {0, 1}, {1, 0}, {-1, 0}};

/* ============================================================================
 * BeliefStore
 * ============================================================================ */

BeliefStore::BeliefStore(const SentienceBudgetConfig& budget)
    : cells(256), budget_(budget) {
    sources_.reserve(32);
}

void BeliefStore::reset_episode(bool preserve_sources) {
    cells.clear();
    boundary_changed = false;
    if (!preserve_sources) {
        sources_.clear();
    }
}

SourceTrust& BeliefStore::ensure_source(int32_t source_id) {
    if (source_id < 0) source_id = 0;
    if (static_cast<size_t>(source_id) >= sources_.size()) {
        size_t new_sz = static_cast<size_t>(source_id) + 1;
        if (new_sz > 4096) new_sz = 4096; /* hard cap */
        sources_.resize(new_sz);
    }
    return sources_[static_cast<size_t>(source_id) % sources_.size()];
}

float BeliefStore::get_source_trust(int32_t source_id) const noexcept {
    if (source_id < 0 || static_cast<size_t>(source_id) >= sources_.size()) {
        return 0.35f;
    }
    return sources_[static_cast<size_t>(source_id)].trust_score;
}

void BeliefStore::contradict_source(int32_t source_id) noexcept {
    if (source_id < 0) return;
    SourceTrust& st = ensure_source(source_id);
    st.claims_contradicted += 1;
    st.trust_score = std::max(0.05f, st.trust_score - 0.25f);
}

void BeliefStore::support_source(int32_t source_id) noexcept {
    if (source_id < 0) return;
    SourceTrust& st = ensure_source(source_id);
    st.claims_supported += 1;
    st.trust_score = std::min(0.95f, st.trust_score + 0.12f);
}

bool BeliefStore::is_passable(int32_t x, int32_t y, bool has_key) const noexcept {
    const BeliefCell* c = cells.find(pack_coord(x, y));
    if (!c) return true;
    if (c->tile_type == SENTIENCE_TILE_WALL || c->tile_type == SENTIENCE_TILE_PIT) return false;
    if (c->tile_type == SENTIENCE_TILE_DOOR && !has_key) return false;
    if (c->tile_type == SENTIENCE_TILE_GATE && !c->gate_open) return false;
    return true;
}

const BeliefCell* BeliefStore::get(int32_t x, int32_t y) const noexcept {
    return cells.find(pack_coord(x, y));
}

void BeliefStore::lower_confidence(int32_t x, int32_t y, float factor) noexcept {
    BeliefCell* c = cells.find(pack_coord(x, y));
    if (c) {
        c->confidence = std::max(0.05f, c->confidence * factor);
    }
}

float BeliefStore::memory_pressure() const noexcept {
    if (budget_.max_belief_size <= 0) return 0.0f;
    return clampf(static_cast<float>(cells.size()) / static_cast<float>(budget_.max_belief_size), 0.0f, 1.0f);
}

void BeliefStore::update_from_observation(
    int32_t step,
    const SentienceCellInput* visible_cells,
    int32_t count,
    int32_t* out_contradictions,
    int32_t* out_source_contradictions
) {
    boundary_changed = false;
    int32_t contradictions = 0;
    int32_t source_contradictions = 0;

    int32_t limit = budget_.max_belief_updates_per_tick > 0
                        ? std::min(count, budget_.max_belief_updates_per_tick)
                        : count;

    for (int32_t i = 0; i < limit; ++i) {
        const SentienceCellInput& cp = visible_cells[i];
        uint64_t key = pack_coord(cp.x, cp.y);
        bool inserted = false;
        BeliefCell& cell = cells.upsert(key, &inserted);

        if (inserted) {
            cell.x = cp.x;
            cell.y = cp.y;
            cell.tile_type = cp.tile_type;
            cell.overlay = cp.overlay;
            cell.source_type = 0;
            cell.gate_open = cp.gate_open;
            cell.relay_active = cp.relay_active;
            cell.sign_source_id = cp.sign_source_id;
            cell.first_seen_step = step;
            cell.last_seen_step = step;
            cell.confidence = 1.0f;
            cell.observed_damage = cp.hazard_damage > 0.0f ? cp.hazard_damage : 0.0f;
            if (cp.tile_type == SENTIENCE_TILE_WALL || cp.tile_type == SENTIENCE_TILE_DOOR ||
                cp.tile_type == SENTIENCE_TILE_GATE || cp.tile_type == SENTIENCE_TILE_PIT ||
                cp.tile_type == SENTIENCE_TILE_HAZARD ||
                cp.overlay != SENTIENCE_OVERLAY_NONE) {
                boundary_changed = true;
            }
        } else {
            bool changed = (cell.tile_type != cp.tile_type) ||
                           (cell.overlay != cp.overlay) ||
                           (cell.gate_open != cp.gate_open);
            int32_t cell_contra = 0;
            if (changed) {
                ++contradictions;
                ++cell_contra;
                boundary_changed = true;
                if (cell.source_type == 1 && cell.sign_source_id >= 0 && !budget_.lite_mode) {
                    contradict_source(cell.sign_source_id);
                    ++source_contradictions;
                }
            } else if (cell.source_type == 1 && cell.sign_source_id >= 0 && !budget_.lite_mode) {
                support_source(cell.sign_source_id);
            }

            cell.tile_type = cp.tile_type;
            cell.overlay = cp.overlay;
            cell.source_type = 0;
            cell.gate_open = cp.gate_open;
            cell.relay_active = cp.relay_active;
            cell.last_seen_step = step;
            cell.confidence = (cell_contra == 0) ? 1.0f : 0.7f;
            if (cp.hazard_damage > 0.0f) {
                cell.observed_damage = cp.hazard_damage;
            }
        }

        /* Handle sign claims when not in lite_mode */
        if (!budget_.lite_mode && cp.has_sign_claim && cp.sign_source_id >= 0) {
            SourceTrust& st = ensure_source(cp.sign_source_id);
            st.claims_made += 1;
            if (st.trust_score >= 0.45f) {
                uint64_t skey = pack_coord(cp.sign_x, cp.sign_y);
                BeliefCell* existing = cells.find(skey);
                if (!existing || existing->source_type == 1) {
                    bool sinserted = false;
                    BeliefCell& sc = cells.upsert(skey, &sinserted);
                    sc.x = cp.sign_x;
                    sc.y = cp.sign_y;
                    sc.tile_type = cp.sign_kind;
                    sc.source_type = 1;
                    sc.sign_source_id = cp.sign_source_id;
                    sc.first_seen_step = sinserted ? step : sc.first_seen_step;
                    sc.last_seen_step = step;
                    sc.confidence = st.trust_score;
                }
            }
        }
    }

    if (budget_.max_belief_size > 0 && static_cast<int32_t>(cells.size()) > budget_.max_belief_size) {
        float target_ratio = std::min(0.9f, static_cast<float>(budget_.max_belief_size) / static_cast<float>(cells.size()));
        consolidate(0, 0, false, target_ratio);
    }

    if (out_contradictions) *out_contradictions = contradictions;
    if (out_source_contradictions) *out_source_contradictions = source_contradictions;
}

void BeliefStore::consolidate(int32_t goal_x, int32_t goal_y, bool has_goal, float keep_ratio) {
    if (cells.empty()) return;
    size_t target = std::max<size_t>(1, static_cast<size_t>(static_cast<float>(cells.size()) * keep_ratio));
    if (budget_.max_belief_size > 0) {
        target = std::min(target, static_cast<size_t>(budget_.max_belief_size));
    }
    if (cells.size() <= target) return;

    consolidate_scratch_.clear();
    consolidate_scratch_.reserve(cells.size());
    cells.for_each([&](uint64_t key, const BeliefCell& c) {
        float score = c.confidence * 10.0f + static_cast<float>(c.last_seen_step) * 0.01f;
        if (c.tile_type == SENTIENCE_TILE_GOAL || c.tile_type == SENTIENCE_TILE_KEY || c.tile_type == SENTIENCE_TILE_DOOR) {
            score += 100.0f;
        }
        if (has_goal) {
            int32_t dist = std::abs(c.x - goal_x) + std::abs(c.y - goal_y);
            score += std::max(0.0f, 20.0f - static_cast<float>(dist));
        }
        consolidate_scratch_.push_back({key, score, c});
    });

    std::nth_element(
        consolidate_scratch_.begin(),
        consolidate_scratch_.begin() + target,
        consolidate_scratch_.end(),
        [](const ConsolidateItem& a, const ConsolidateItem& b) { return a.score > b.score; }
    );

    cells.clear();
    for (size_t i = 0; i < target; ++i) {
        BeliefCell& slot = cells.upsert(consolidate_scratch_[i].key);
        slot = consolidate_scratch_[i].cell;
    }
}

/* ============================================================================
 * HomeostasisController
 * ============================================================================ */

HomeostasisController::HomeostasisController(float max_e) noexcept {
    reset(max_e);
}

void HomeostasisController::reset(float max_e) noexcept {
    max_energy = max_e > 0.0f ? max_e : 100.0f;
    energy = max_energy;
    stress = 0.0f;
    confidence = 0.7f;
    uncertainty = 0.5f;
    memory_pressure = 0.0f;
    goal_progress = 0.0f;
}

void HomeostasisController::update(
    float e, uint8_t last_event, float last_damage,
    float belief_ratio, float unknown_ratio, float g_prog,
    float prediction_error
) noexcept {
    energy = std::max(0.0f, e);
    memory_pressure = clampf(belief_ratio, 0.0f, 1.0f);
    uncertainty = clampf(0.85f * unknown_ratio + 0.3f * prediction_error, 0.0f, 1.0f);
    goal_progress = clampf(g_prog, 0.0f, 1.0f);

    float er = max_energy > 0.0f ? clampf(energy / max_energy, 0.0f, 1.0f) : 0.0f;
    float stress_delta = -0.06f;
    if (last_damage > 0.0f) {
        stress_delta += std::min(0.35f, 0.12f + last_damage / std::max(1.0f, max_energy));
    }
    if (last_event == SENTIENCE_EVENT_BLOCKED) stress_delta += 0.15f;
    if (er < 0.3f) stress_delta += 0.12f;
    if (prediction_error > 0.3f) stress_delta += 0.10f * prediction_error;
    stress = clampf(stress + stress_delta, 0.0f, 1.0f);

    float conf_delta = 0.03f;
    if (last_event == SENTIENCE_EVENT_BLOCKED || last_event == SENTIENCE_EVENT_HAZARD ||
        last_event == SENTIENCE_EVENT_CRACK || last_event == SENTIENCE_EVENT_TRAP) {
        conf_delta = -0.12f;
    } else if (prediction_error > 0.3f) {
        conf_delta = -0.08f;
    } else if (last_event == SENTIENCE_EVENT_PICKED_KEY || last_event == SENTIENCE_EVENT_UNLOCKED_DOOR ||
               last_event == SENTIENCE_EVENT_COLLECTED_CACHE || last_event == SENTIENCE_EVENT_GOAL_REACHED) {
        conf_delta = 0.12f;
    }
    confidence = clampf(confidence + conf_delta, 0.05f, 0.98f);
}

float HomeostasisController::hazard_multiplier(float documented_hazard_damage) const noexcept {
    if (documented_hazard_damage >= energy && documented_hazard_damage > 0.0f) {
        return 25.0f;
    }
    float er = max_energy > 0.0f ? clampf(energy / max_energy, 0.0f, 1.0f) : 0.0f;
    float mult = 1.0f;
    if (er < 0.3f) mult *= 2.0f;
    if (stress > 0.8f) mult *= 1.5f;
    return mult;
}

/* ============================================================================
 * AntiStuckMonitor
 * ============================================================================ */

void AntiStuckMonitor::reset() noexcept {
    pos_head_ = 0;
    pos_count_ = 0;
    consecutive_blocks_ = 0;
    stuck_flag_ = false;
    for (int32_t i = 0; i < BLACKLIST_CAP; ++i) {
        blacklist_[i].expires_step = -1;
    }
}

void AntiStuckMonitor::record_step(int32_t step, int32_t x, int32_t y, bool blocked, int32_t blacklist_ttl) noexcept {
    uint64_t k = pack_coord(x, y);
    pos_history_[pos_head_] = k;
    pos_head_ = (pos_head_ + 1) % HISTORY_CAP;
    if (pos_count_ < HISTORY_CAP) ++pos_count_;

    if (blocked) {
        ++consecutive_blocks_;
    } else {
        consecutive_blocks_ = 0;
    }

    bool oscillating = false;
    if (pos_count_ >= 6) {
        uint64_t u0 = pos_history_[(pos_head_ - 1 + HISTORY_CAP) % HISTORY_CAP];
        uint64_t u1 = u0;
        int uniq = 1;
        for (int i = 2; i <= 6; ++i) {
            uint64_t p = pos_history_[(pos_head_ - i + HISTORY_CAP) % HISTORY_CAP];
            if (p != u0 && p != u1) {
                if (uniq == 1) { u1 = p; uniq = 2; }
                else { uniq = 3; break; }
            }
        }
        oscillating = (uniq <= 2);
    }

    stuck_flag_ = (consecutive_blocks_ >= 2) || oscillating;
    if (stuck_flag_) {
        int slot_idx = 0;
        int32_t oldest_exp = blacklist_[0].expires_step;
        for (int i = 0; i < BLACKLIST_CAP; ++i) {
            if (blacklist_[i].key == k || blacklist_[i].expires_step <= step) {
                slot_idx = i;
                break;
            }
            if (blacklist_[i].expires_step < oldest_exp) {
                oldest_exp = blacklist_[i].expires_step;
                slot_idx = i;
            }
        }
        blacklist_[slot_idx].key = k;
        blacklist_[slot_idx].expires_step = step + blacklist_ttl;
    }
}

bool AntiStuckMonitor::is_blacklisted(int32_t x, int32_t y, int32_t step) const noexcept {
    uint64_t k = pack_coord(x, y);
    for (int i = 0; i < BLACKLIST_CAP; ++i) {
        if (blacklist_[i].expires_step > step && blacklist_[i].key == k) {
            return true;
        }
    }
    return false;
}

/* ============================================================================
 * Navigator (Generation-Stamped Zero-Alloc Search)
 * ============================================================================ */

Navigator::Navigator(const SentienceBudgetConfig& budget) : budget_(budget) {
    slots_.resize(2048); /* power of 2 */
    open_heap_.reserve(512);
    bfs_queue_.reserve(512);
    cached_path.reserve(128);
}

void Navigator::reset_episode() noexcept {
    cached_path.clear();
    cached_path_index = 0;
    has_cached_goal = false;
    last_plan_step = -999;
    replans_per_episode = 0;
    total_nodes_expanded = 0;
}

void Navigator::next_search_gen() {
    ++search_gen_;
    if (search_gen_ == 0) {
        for (auto& s : slots_) s.gen = 0;
        search_gen_ = 1;
    }
}

Navigator::SearchSlot& Navigator::get_slot(uint64_t key) {
    /* Rehash if needed? With max_nodes=200..500, 2048 slots is >4x headroom.
       Grow dynamically only if search needs more slots. */
    size_t mask = slots_.size() - 1;
    size_t idx = static_cast<size_t>(hash_u64(key)) & mask;
    size_t probes = 0;
    while (true) {
        SearchSlot& s = slots_[idx];
        if (s.gen != search_gen_) {
            s.key = key;
            s.gen = search_gen_;
            s.g = 1e30f;
            s.parent = 0;
            s.closed = 0;
            s.has_parent = 0;
            return s;
        }
        if (s.key == key) return s;
        idx = (idx + 1) & mask;
        if (++probes >= slots_.size() / 2) {
            /* Rare fallback: resize slots_ and restart current search slot table */
            slots_.resize(slots_.size() * 2);
            next_search_gen();
            return get_slot(key);
        }
    }
}

const Navigator::SearchSlot* Navigator::peek_slot(uint64_t key) const noexcept {
    size_t mask = slots_.size() - 1;
    size_t idx = static_cast<size_t>(hash_u64(key)) & mask;
    while (true) {
        const SearchSlot& s = slots_[idx];
        if (s.gen != search_gen_) return nullptr;
        if (s.key == key) return &s;
        idx = (idx + 1) & mask;
    }
}

float Navigator::cell_cost(
    int32_t x, int32_t y, const BeliefStore& beliefs,
    float hazard_multiplier, const AntiStuckMonitor& anti_stuck, int32_t step
) const noexcept {
    if (anti_stuck.is_blacklisted(x, y, step)) return 100.0f;
    const BeliefCell* c = beliefs.get(x, y);
    if (!c) return 1.25f;
    float cost = 1.0f;
    if (c->tile_type == SENTIENCE_TILE_HAZARD || c->overlay == SENTIENCE_OVERLAY_FIRE) {
        float dmg = c->observed_damage > 0.0f ? c->observed_damage : 5.0f;
        cost += dmg * hazard_multiplier;
    } else if (c->overlay == SENTIENCE_OVERLAY_CRACK) {
        cost += 3.0f * std::min(3.0f, hazard_multiplier);
    } else if (c->overlay == SENTIENCE_OVERLAY_TRAP) {
        cost += 12.0f * hazard_multiplier;
    }
    return cost;
}

void Navigator::reconstruct_path(uint64_t start_key, uint64_t end_key) {
    cached_path.clear();
    cached_path_index = 0;
    uint64_t curr = end_key;
    int guard = 0;
    while (guard++ < 4096) {
        int32_t x, y;
        unpack_coord(curr, x, y);
        cached_path.push_back({x, y});
        if (curr == start_key) break;
        const SearchSlot* s = peek_slot(curr);
        if (!s || !s->has_parent) break;
        curr = s->parent;
    }
    std::reverse(cached_path.begin(), cached_path.end());
}

bool Navigator::try_cached_fast(
    int32_t pos_x, int32_t pos_y,
    const BeliefStore& beliefs,
    int32_t step,
    bool has_key,
    const AntiStuckMonitor& anti_stuck,
    int32_t& out_next_x, int32_t& out_next_y
) noexcept {
    if (beliefs.boundary_changed || cached_path.size() < 2) return false;
    bool located = cached_path_index < cached_path.size() &&
                   cached_path[cached_path_index].x == pos_x &&
                   cached_path[cached_path_index].y == pos_y;
    if (cached_path_index >= cached_path.size() ||
        cached_path[cached_path_index].x != pos_x ||
        cached_path[cached_path_index].y != pos_y) {
        if (cached_path_index + 1 < cached_path.size() &&
            cached_path[cached_path_index + 1].x == pos_x &&
            cached_path[cached_path_index + 1].y == pos_y) {
            ++cached_path_index;
            located = true;
        } else {
            for (size_t i = 0; i < cached_path.size(); ++i) {
                if (cached_path[i].x == pos_x && cached_path[i].y == pos_y) {
                    cached_path_index = i;
                    located = true;
                    break;
                }
            }
        }
    }
    if (!located) return false;
    if (cached_path_index + 1 >= cached_path.size()) return false;

    int32_t nx = cached_path[cached_path_index + 1].x;
    int32_t ny = cached_path[cached_path_index + 1].y;
    if (!beliefs.is_passable(nx, ny, has_key) || anti_stuck.is_blacklisted(nx, ny, step)) {
        return false;
    }
    out_next_x = nx;
    out_next_y = ny;
    return true;
}

Navigator::PlanOutput Navigator::plan(
    int32_t start_x, int32_t start_y,
    int32_t goal_x, int32_t goal_y,
    const BeliefStore& beliefs,
    int32_t step,
    bool has_key,
    float hazard_multiplier,
    const AntiStuckMonitor& anti_stuck,
    bool force_replan
) {
    PlanOutput out;
    if (!force_replan && !beliefs.boundary_changed && has_cached_goal &&
        cached_goal_x == goal_x && cached_goal_y == goal_y &&
        (step - last_plan_step) < budget_.re_plan_interval) {
        int32_t nx = 0, ny = 0;
        if (try_cached_fast(start_x, start_y, beliefs, step, has_key, anti_stuck, nx, ny)) {
            out.found = true;
            out.replanned = false;
            out.algorithm = SENTIENCE_ALGO_ASTAR;
            out.next_x = nx;
            out.next_y = ny;
            out.has_next = true;
            return out;
        }
    }

    ++replans_per_episode;
    last_plan_step = step;
    cached_goal_x = goal_x;
    cached_goal_y = goal_y;
    has_cached_goal = true;

    int32_t max_nodes = budget_.max_nodes_expanded_per_tick > 0 ? budget_.max_nodes_expanded_per_tick : 200;
    next_search_gen();
    open_heap_.clear();

    uint64_t start_key = pack_coord(start_x, start_y);
    uint64_t goal_key = pack_coord(goal_x, goal_y);
    float start_h = static_cast<float>(std::abs(start_x - goal_x) + std::abs(start_y - goal_y));

    SearchSlot& s_start = get_slot(start_key);
    s_start.g = 0.0f;
    open_heap_.push_back({start_h, 0.0f, start_key});

    uint64_t best_partial = start_key;
    float best_h = start_h;
    int32_t nodes = 0;

    while (!open_heap_.empty()) {
        if (nodes >= max_nodes) {
            out.info_loss = true;
            break;
        }
        std::pop_heap(open_heap_.begin(), open_heap_.end(), std::greater<HeapNode>{});
        HeapNode top = open_heap_.back();
        open_heap_.pop_back();

        SearchSlot& curr_slot = get_slot(top.key);
        if (curr_slot.closed) continue;
        curr_slot.closed = 1;
        ++nodes;

        int32_t cx, cy;
        unpack_coord(top.key, cx, cy);
        float curr_h = static_cast<float>(std::abs(cx - goal_x) + std::abs(cy - goal_y));
        if (curr_h < best_h && top.key != start_key) {
            best_h = curr_h;
            best_partial = top.key;
        }

        if (top.key == goal_key) {
            reconstruct_path(start_key, goal_key);
            total_nodes_expanded += nodes;
            out.found = true;
            out.replanned = true;
            out.nodes_expanded = nodes;
            out.algorithm = SENTIENCE_ALGO_ASTAR;
            if (cached_path.size() >= 2) {
                out.next_x = cached_path[1].x;
                out.next_y = cached_path[1].y;
                out.has_next = true;
            }
            return out;
        }

        for (int d = 0; d < 4; ++d) {
            int32_t nx = cx + DIRS[d][0];
            int32_t ny = cy + DIRS[d][1];
            uint64_t nkey = pack_coord(nx, ny);
            const SearchSlot* existing = peek_slot(nkey);
            if (existing && existing->closed) continue;
            if (!beliefs.is_passable(nx, ny, has_key)) continue;

            float step_c = cell_cost(nx, ny, beliefs, hazard_multiplier, anti_stuck, step);
            float ng = top.g + step_c;
            SearchSlot& nslot = get_slot(nkey);
            if (ng < nslot.g) {
                nslot.g = ng;
                nslot.parent = top.key;
                nslot.has_parent = 1;
                float nh = static_cast<float>(std::abs(nx - goal_x) + std::abs(ny - goal_y));
                open_heap_.push_back({ng + nh, ng, nkey});
                std::push_heap(open_heap_.begin(), open_heap_.end(), std::greater<HeapNode>{});
            }
        }
    }

    total_nodes_expanded += nodes;
    out.replanned = true;
    out.nodes_expanded = nodes;
    out.algorithm = SENTIENCE_ALGO_ASTAR;

    if (best_partial != start_key) {
        reconstruct_path(start_key, best_partial);
        out.found = true;
        if (cached_path.size() >= 2) {
            out.next_x = cached_path[1].x;
            out.next_y = cached_path[1].y;
            out.has_next = true;
        }
    }
    return out;
}

Navigator::PlanOutput Navigator::find_frontier_bfs(
    int32_t start_x, int32_t start_y,
    const BeliefStore& beliefs,
    int32_t step,
    bool has_key,
    const AntiStuckMonitor& anti_stuck
) {
    PlanOutput out;
    out.algorithm = SENTIENCE_ALGO_BFS;
    out.replanned = true;

    int32_t max_nodes = budget_.max_nodes_expanded_per_tick > 0 ? budget_.max_nodes_expanded_per_tick : 200;
    next_search_gen();
    bfs_queue_.clear();

    uint64_t start_key = pack_coord(start_x, start_y);
    SearchSlot& s_start = get_slot(start_key);
    s_start.closed = 1;
    bfs_queue_.push_back(start_key);

    size_t q_head = 0;
    int32_t nodes = 0;
    while (q_head < bfs_queue_.size() && nodes < max_nodes) {
        uint64_t curr = bfs_queue_[q_head++];
        ++nodes;
        int32_t cx, cy;
        unpack_coord(curr, cx, cy);

        for (int d = 0; d < 4; ++d) {
            int32_t nx = cx + DIRS[d][0];
            int32_t ny = cy + DIRS[d][1];
            uint64_t nkey = pack_coord(nx, ny);
            const BeliefCell* bcell = beliefs.get(nx, ny);
            if (!bcell) {
                if (!anti_stuck.is_blacklisted(nx, ny, step)) {
                    SearchSlot& nslot = get_slot(nkey);
                    nslot.parent = curr;
                    nslot.has_parent = 1;
                    reconstruct_path(start_key, nkey);
                    total_nodes_expanded += nodes;
                    out.found = true;
                    out.nodes_expanded = nodes;
                    if (cached_path.size() >= 2) {
                        out.next_x = cached_path[1].x;
                        out.next_y = cached_path[1].y;
                        out.has_next = true;
                    }
                    return out;
                }
                continue;
            }
            const SearchSlot* existing = peek_slot(nkey);
            if (existing && existing->closed) continue;
            if (!beliefs.is_passable(nx, ny, has_key)) continue;

            SearchSlot& nslot = get_slot(nkey);
            nslot.closed = 1;
            nslot.parent = curr;
            nslot.has_parent = 1;
            bfs_queue_.push_back(nkey);
        }
    }

    total_nodes_expanded += nodes;
    out.nodes_expanded = nodes;
    return out;
}

/* ============================================================================
 * BrainInstance
 * ============================================================================ */

BrainInstance::BrainInstance(uint64_t seed, float max_energy, const SentienceBudgetConfig& cfg)
    : config_(cfg),
      rng_(seed),
      beliefs_(cfg),
      homeostasis_(max_energy),
      navigator_(cfg),
      last_energy_(max_energy) {}

void BrainInstance::reset_episode(float max_energy, uint8_t preserve_sources) {
    beliefs_.reset_episode(preserve_sources != 0);
    homeostasis_.reset(max_energy);
    anti_stuck_.reset();
    navigator_.reset_episode();
    max_hazard_damage_observed_ = 5.0f;
    last_pred_.valid = false;
    false_trust_count_ = 0;
    last_energy_ = max_energy;
}

float BrainInstance::compute_local_unknown_ratio(int32_t px, int32_t py, int32_t vis_count) const noexcept {
    int32_t r = std::max(1, config_.local_uncertainty_radius);
    int32_t local_total = (2 * r + 1) * (2 * r + 1);
    if (beliefs_.cells.empty()) return 1.0f;

    int32_t local_known = 0;
    if (static_cast<int32_t>(beliefs_.cells.size()) >= local_total) {
        for (int32_t dx = -r; dx <= r; ++dx) {
            for (int32_t dy = -r; dy <= r; ++dy) {
                if (beliefs_.get(px + dx, py + dy) != nullptr) {
                    ++local_known;
                }
            }
        }
    } else {
        beliefs_.cells.for_each([&](uint64_t, const BeliefCell& c) {
            if (std::abs(c.x - px) <= r && std::abs(c.y - py) <= r) {
                ++local_known;
            }
        });
    }

    if (vis_count == 0 && local_known == 0) return 1.0f;
    return clampf(1.0f - (static_cast<float>(local_known) / static_cast<float>(local_total)), 0.0f, 1.0f);
}

void BrainInstance::record_prediction(int32_t step, uint8_t action, int32_t px, int32_t py, int32_t nx, int32_t ny, bool has_key) noexcept {
    if (config_.lite_mode) return;
    last_pred_.valid = true;
    last_pred_.step = step;
    last_pred_.action = action;
    last_pred_.curr_x = px;
    last_pred_.curr_y = py;
    last_pred_.exp_x = nx;
    last_pred_.exp_y = ny;
    last_pred_.exp_passable = beliefs_.is_passable(nx, ny, has_key);
    const BeliefCell* c = beliefs_.get(nx, ny);
    last_pred_.exp_damage = (c && c->tile_type == SENTIENCE_TILE_HAZARD)
                                ? (c->observed_damage > 0.0f ? c->observed_damage : 5.0f)
                                : 0.0f;
    last_pred_.used_source_id = (c && c->source_type == 1) ? c->sign_source_id : -1;
}

void BrainInstance::step_cached_fast(const SentienceObservationInput& obs, SentienceCommandOutput& out_cmd) {
    auto t0 = std::chrono::steady_clock::now();
    int32_t nx = 0, ny = 0;
    const float energy = std::isfinite(obs.energy) ? std::max(0.0f, obs.energy) : 0.0f;
    const float energy_ratio = homeostasis_.max_energy > 0.0f
                                   ? energy / homeostasis_.max_energy
                                   : 0.0f;
    bool has_known_cache = false;
    if (energy_ratio < 0.7f) {
        beliefs_.cells.for_each([&](uint64_t, const BeliefCell& cell) {
            if (cell.tile_type == SENTIENCE_TILE_CACHE &&
                (cell.x != obs.pos_x || cell.y != obs.pos_y)) {
                has_known_cache = true;
            }
        });
    }
    bool observation_changed = obs.goal_reached != 0 ||
                               (obs.last_action_event != SENTIENCE_EVENT_NONE &&
                                obs.last_action_event != SENTIENCE_EVENT_MOVED) ||
                               (obs.has_goal == 0 && navigator_.has_cached_goal) ||
                               (obs.has_goal != 0 &&
                                (!navigator_.has_cached_goal ||
                                 navigator_.cached_goal_x != obs.goal_x ||
                                 navigator_.cached_goal_y != obs.goal_y)) ||
                               energy <= max_hazard_damage_observed_;
    if (obs.visible_cells && obs.visible_cell_count > 0) {
        for (int32_t i = 0; i < obs.visible_cell_count && !observation_changed; ++i) {
            const SentienceCellInput& cell = obs.visible_cells[i];
            const BeliefCell* known = beliefs_.get(cell.x, cell.y);
            if (!known) {
                observation_changed =
                    cell.tile_type == SENTIENCE_TILE_WALL ||
                    cell.tile_type == SENTIENCE_TILE_HAZARD ||
                    cell.tile_type == SENTIENCE_TILE_DOOR ||
                    cell.tile_type == SENTIENCE_TILE_GATE ||
                    cell.tile_type == SENTIENCE_TILE_PIT ||
                    cell.tile_type == SENTIENCE_TILE_CACHE ||
                    cell.overlay != SENTIENCE_OVERLAY_NONE;
            } else {
                observation_changed =
                    known->tile_type != cell.tile_type ||
                    known->overlay != cell.overlay ||
                    known->gate_open != cell.gate_open ||
                    known->relay_active != cell.relay_active ||
                    (cell.hazard_damage > 0.0f &&
                     cell.hazard_damage != known->observed_damage);
            }
        }
    }
    if (has_known_cache || observation_changed) {
        step(obs, out_cmd);
        return;
    }
    if (navigator_.try_cached_fast(obs.pos_x, obs.pos_y, beliefs_, obs.step, obs.has_key != 0, anti_stuck_, nx, ny)) {
        ++total_ticks_;
        auto t1 = std::chrono::steady_clock::now();
        double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
        out_cmd.action = delta_to_action(nx - obs.pos_x, ny - obs.pos_y);
        out_cmd.algorithm_used = SENTIENCE_ALGO_ASTAR_CACHED;
        out_cmd.is_escaping_stuck = 0;
        out_cmd.info_loss = 0;
        out_cmd.target_x = nx;
        out_cmd.target_y = ny;
        out_cmd.has_target = 1;
        out_cmd.cached_fast_hit = 1;
        out_cmd.confidence = homeostasis_.confidence;
        out_cmd.stress = homeostasis_.stress;
        out_cmd.uncertainty = homeostasis_.uncertainty;
        out_cmd.nodes_expanded = 0;
        out_cmd.tick_time_ms = ms;
        return;
    }
    step(obs, out_cmd);
}

void BrainInstance::step(const SentienceObservationInput& obs, SentienceCommandOutput& out_cmd) {
    auto t0 = std::chrono::steady_clock::now();
    ++total_ticks_;

    float energy = std::isfinite(obs.energy) ? std::max(0.0f, obs.energy) : 0.0f;
    float dmg = (std::isfinite(obs.last_damage) && obs.last_damage >= 0.0f) ? obs.last_damage : 0.0f;

    /* 1. Prediction Error Evaluation (skipped in lite_mode) */
    float pred_err = 0.0f;
    if (!config_.lite_mode && last_pred_.valid) {
        bool blocked = (obs.last_action_event == SENTIENCE_EVENT_BLOCKED) ||
                       (last_pred_.exp_passable &&
                        (last_pred_.exp_x != obs.pos_x || last_pred_.exp_y != obs.pos_y) &&
                        last_pred_.action < SENTIENCE_ACTION_WAIT);
        if (blocked) {
            pred_err = 0.8f;
            beliefs_.lower_confidence(last_pred_.exp_x, last_pred_.exp_y, 0.5f);
            if (last_pred_.used_source_id >= 0) {
                beliefs_.contradict_source(last_pred_.used_source_id);
                ++false_trust_count_;
            }
        } else if (dmg > last_pred_.exp_damage + 0.5f) {
            pred_err = 0.6f;
            if (last_pred_.used_source_id >= 0) {
                beliefs_.contradict_source(last_pred_.used_source_id);
                ++false_trust_count_;
            }
        }
    }

    /* 2. Belief Update */
    int32_t contradictions = 0, source_contradictions = 0;
    if (obs.visible_cells && obs.visible_cell_count > 0) {
        for (int32_t i = 0; i < obs.visible_cell_count; ++i) {
            const SentienceCellInput& cell = obs.visible_cells[i];
            if (cell.tile_type == SENTIENCE_TILE_HAZARD && cell.hazard_damage > 0.0f) {
                max_hazard_damage_observed_ =
                    std::max(max_hazard_damage_observed_, cell.hazard_damage);
            }
        }
        beliefs_.update_from_observation(obs.step, obs.visible_cells, obs.visible_cell_count,
                                         &contradictions, &source_contradictions);
    }

    /* 3. Homeostasis Update */
    last_energy_ = energy;
    float unknown_ratio = compute_local_unknown_ratio(obs.pos_x, obs.pos_y, obs.visible_cell_count);
    float goal_progress = obs.goal_reached ? 1.0f : (obs.has_key ? 0.5f : 0.1f);
    homeostasis_.update(energy, obs.last_action_event, dmg, beliefs_.memory_pressure(),
                        unknown_ratio, goal_progress, pred_err);

    if (homeostasis_.needs_consolidation()) {
        beliefs_.consolidate(obs.goal_x, obs.goal_y, obs.has_goal != 0, 0.7f);
    }

    /* 4. Anti-Stuck Update */
    bool blocked_now = (obs.last_action_event == SENTIENCE_EVENT_BLOCKED);
    anti_stuck_.record_step(obs.step, obs.pos_x, obs.pos_y, blocked_now,
                            homeostasis_.recommended_blacklist_ttl(5));

    /* 5. Planning & Action Selection */
    uint8_t action = SENTIENCE_ACTION_WAIT;
    uint8_t algo = SENTIENCE_ALGO_WAIT;
    int32_t target_x = obs.pos_x;
    int32_t target_y = obs.pos_y;
    uint8_t has_target = 0;
    uint8_t escaping = 0;
    uint8_t info_loss = 0;
    int32_t nodes_expanded = 0;

    if (obs.goal_reached) {
        action = SENTIENCE_ACTION_WAIT;
        algo = SENTIENCE_ALGO_WAIT;
    } else if (anti_stuck_.is_stuck()) {
        escaping = 1;
        algo = SENTIENCE_ALGO_ESCAPE;
        int32_t cand_x[4], cand_y[4];
        int32_t cand_n = 0;
        for (int d = 0; d < 4; ++d) {
            int32_t nx = obs.pos_x + DIRS[d][0];
            int32_t ny = obs.pos_y + DIRS[d][1];
            if (beliefs_.is_passable(nx, ny, obs.has_key != 0) &&
                !anti_stuck_.is_blacklisted(nx, ny, obs.step)) {
                cand_x[cand_n] = nx;
                cand_y[cand_n] = ny;
                ++cand_n;
            }
        }
        if (cand_n > 0) {
            int32_t pick = rng_.next_index(cand_n);
            target_x = cand_x[pick];
            target_y = cand_y[pick];
            has_target = 1;
            action = delta_to_action(target_x - obs.pos_x, target_y - obs.pos_y);
        }
    } else {
        float h_mult = homeostasis_.hazard_multiplier(max_hazard_damage_observed_);
        Navigator::PlanOutput plan_res;
        target_x = obs.goal_x;
        target_y = obs.goal_y;
        bool targeting_cache = false;
        const float energy_ratio = homeostasis_.max_energy > 0.0f
                                       ? energy / homeostasis_.max_energy
                                       : 0.0f;
        if (obs.has_goal && energy_ratio < 0.7f) {
            int32_t nearest_distance = INT32_MAX;
            beliefs_.cells.for_each([&](uint64_t, const BeliefCell& cell) {
                if (cell.tile_type != SENTIENCE_TILE_CACHE ||
                    (cell.x == obs.pos_x && cell.y == obs.pos_y)) {
                    return;
                }
                const int32_t distance = std::abs(cell.x - obs.pos_x) +
                                         std::abs(cell.y - obs.pos_y);
                if (distance < nearest_distance) {
                    nearest_distance = distance;
                    target_x = cell.x;
                    target_y = cell.y;
                    targeting_cache = true;
                }
            });
        }

        if (obs.has_goal) {
            plan_res = navigator_.plan(
                obs.pos_x, obs.pos_y, target_x, target_y,
                beliefs_, obs.step, obs.has_key != 0, h_mult, anti_stuck_,
                contradictions > 0
            );
        }
        if (targeting_cache && !plan_res.has_next) {
            target_x = obs.goal_x;
            target_y = obs.goal_y;
            plan_res = navigator_.plan(
                obs.pos_x, obs.pos_y, target_x, target_y,
                beliefs_, obs.step, obs.has_key != 0, h_mult, anti_stuck_,
                true
            );
        }
        if (!plan_res.has_next) {
            auto bfs_res = navigator_.find_frontier_bfs(
                obs.pos_x, obs.pos_y, beliefs_, obs.step, obs.has_key != 0, anti_stuck_
            );
            plan_res.nodes_expanded += bfs_res.nodes_expanded;
            if (bfs_res.has_next) {
                plan_res.found = true;
                plan_res.next_x = bfs_res.next_x;
                plan_res.next_y = bfs_res.next_y;
                plan_res.has_next = true;
                plan_res.algorithm = SENTIENCE_ALGO_BFS;
            }
        }

        nodes_expanded = plan_res.nodes_expanded;
        info_loss = plan_res.info_loss ? 1 : 0;
        algo = plan_res.algorithm;

        if (plan_res.has_next) {
            target_x = plan_res.next_x;
            target_y = plan_res.next_y;
            has_target = 1;
            action = delta_to_action(target_x - obs.pos_x, target_y - obs.pos_y);
        } else {
            /* Fallback passable neighbor */
            for (int d = 0; d < 4; ++d) {
                int32_t nx = obs.pos_x + DIRS[d][0];
                int32_t ny = obs.pos_y + DIRS[d][1];
                if (beliefs_.is_passable(nx, ny, obs.has_key != 0)) {
                    target_x = nx;
                    target_y = ny;
                    has_target = 1;
                    action = delta_to_action(nx - obs.pos_x, ny - obs.pos_y);
                    algo = SENTIENCE_ALGO_ESCAPE;
                    break;
                }
            }
        }
    }

    record_prediction(obs.step, action, obs.pos_x, obs.pos_y, target_x, target_y, obs.has_key != 0);

    auto t1 = std::chrono::steady_clock::now();
    double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();

    out_cmd.action = action;
    out_cmd.algorithm_used = algo;
    out_cmd.is_escaping_stuck = escaping;
    out_cmd.info_loss = info_loss;
    out_cmd.target_x = target_x;
    out_cmd.target_y = target_y;
    out_cmd.has_target = has_target;
    out_cmd.cached_fast_hit = 0;
    out_cmd.confidence = homeostasis_.confidence;
    out_cmd.stress = homeostasis_.stress;
    out_cmd.uncertainty = homeostasis_.uncertainty;
    out_cmd.nodes_expanded = nodes_expanded;
    out_cmd.tick_time_ms = ms;
}

void BrainInstance::get_stats(SentienceBrainStats& out_stats) const noexcept {
    out_stats.total_ticks = total_ticks_;
    out_stats.belief_cell_count = static_cast<int32_t>(beliefs_.cells.size());
    out_stats.false_trust_count = false_trust_count_;
    out_stats.energy = homeostasis_.energy;
    out_stats.stress = homeostasis_.stress;
    out_stats.confidence = homeostasis_.confidence;
    out_stats.uncertainty = homeostasis_.uncertainty;
    out_stats.memory_pressure = homeostasis_.memory_pressure;
    out_stats.total_nodes_expanded = navigator_.total_nodes_expanded;
    out_stats.replans_per_episode = navigator_.replans_per_episode;
    out_stats.estimated_memory_bytes = sizeof(BrainInstance) + beliefs_.cells.memory_bytes();
}

float BrainInstance::get_source_trust(int32_t source_id) const noexcept {
    return beliefs_.get_source_trust(source_id);
}

} // namespace sentience

/* ============================================================================
 * C ABI Exports
 * ============================================================================ */

struct SentienceBrainHandle {
    sentience::BrainInstance impl;
    SentienceBrainHandle(uint64_t seed, float max_energy, const SentienceBudgetConfig& cfg)
        : impl(seed, max_energy, cfg) {}
};

extern "C" {

SENTIENCE_API SentienceBudgetConfig sentience_default_config(void) {
    SentienceBudgetConfig cfg{};
    cfg.max_nodes_expanded_per_tick = 200;
    cfg.max_belief_updates_per_tick = 50;
    cfg.max_belief_size = 10000;
    cfg.re_plan_interval = 5;
    cfg.local_uncertainty_radius = 5;
    cfg.lite_mode = 0;
    return cfg;
}

SENTIENCE_API SentienceBrainHandle* sentience_brain_create(
    uint64_t seed, float max_energy, const SentienceBudgetConfig* config
) {
    SentienceBudgetConfig cfg = config ? *config : sentience_default_config();
    return new (std::nothrow) SentienceBrainHandle(seed, max_energy, cfg);
}

SENTIENCE_API void sentience_brain_destroy(SentienceBrainHandle* brain) {
    delete brain;
}

SENTIENCE_API void sentience_brain_reset_episode(
    SentienceBrainHandle* brain, float max_energy, uint8_t preserve_sources
) {
    if (brain) brain->impl.reset_episode(max_energy, preserve_sources);
}

SENTIENCE_API void sentience_brain_step(
    SentienceBrainHandle* brain,
    const SentienceObservationInput* obs,
    SentienceCommandOutput* out_cmd
) {
    if (brain && obs && out_cmd) {
        brain->impl.step(*obs, *out_cmd);
    }
}

SENTIENCE_API void sentience_brain_step_cached_fast(
    SentienceBrainHandle* brain,
    const SentienceObservationInput* obs,
    SentienceCommandOutput* out_cmd
) {
    if (brain && obs && out_cmd) {
        brain->impl.step_cached_fast(*obs, *out_cmd);
    }
}

SENTIENCE_API void sentience_brain_step_batch(
    SentienceBrainHandle** brains,
    const SentienceObservationInput* observations,
    SentienceCommandOutput* out_commands,
    int32_t count,
    uint8_t use_cached_fast
) {
    if (!brains || !observations || !out_commands || count <= 0) return;
    if (use_cached_fast) {
        for (int32_t i = 0; i < count; ++i) {
            if (brains[i]) brains[i]->impl.step_cached_fast(observations[i], out_commands[i]);
        }
    } else {
        for (int32_t i = 0; i < count; ++i) {
            if (brains[i]) brains[i]->impl.step(observations[i], out_commands[i]);
        }
    }
}

SENTIENCE_API int32_t sentience_brain_step_batch_sliced(
    SentienceBrainHandle** brains,
    const SentienceObservationInput* observations,
    SentienceCommandOutput* out_commands,
    int32_t count,
    int32_t* in_out_cursor,
    double max_budget_us,
    uint8_t use_cached_fast
) {
    if (!brains || !observations || !out_commands || count <= 0) return 0;
    int32_t cursor = (in_out_cursor && *in_out_cursor >= 0) ? (*in_out_cursor % count) : 0;
    auto t_start = std::chrono::steady_clock::now();
    int32_t stepped = 0;
    while (stepped < count) {
        int32_t idx = (cursor + stepped) % count;
        if (brains[idx]) {
            if (use_cached_fast) {
                brains[idx]->impl.step_cached_fast(observations[idx], out_commands[idx]);
            } else {
                brains[idx]->impl.step(observations[idx], out_commands[idx]);
            }
        }
        ++stepped;
        if (max_budget_us > 0.0 && (stepped & 7) == 0) {
            double elapsed_us = std::chrono::duration<double, std::micro>(
                std::chrono::steady_clock::now() - t_start
            ).count();
            if (elapsed_us >= max_budget_us) break;
        }
    }
    if (in_out_cursor) {
        *in_out_cursor = (cursor + stepped) % count;
    }
    return stepped;
}

SENTIENCE_API void sentience_brain_get_stats(
    const SentienceBrainHandle* brain, SentienceBrainStats* out_stats
) {
    if (brain && out_stats) brain->impl.get_stats(*out_stats);
}

SENTIENCE_API float sentience_brain_get_source_trust(
    const SentienceBrainHandle* brain, int32_t source_id
) {
    return brain ? brain->impl.get_source_trust(source_id) : 0.35f;
}

} // extern "C"
