#pragma once

#include "judgment.hpp"
#include <atomic>
#include <chrono>
#include <optional>

namespace dupre {
using Clock = std::chrono::steady_clock;
struct Limits {
    int depth = 3, work = -1;
    Clock::time_point deadline = Clock::time_point::max();
    const std::atomic<bool> *cancel = nullptr;
};

struct Plan {
    Action action{};
    std::optional<Type> promotion;
    bool operator==(const Plan &p) const { return action == p.action && promotion == p.promotion; }
};

// A fourth entry can only be a resolved terminal witness.
struct Line {
    int score{};
    std::array<Plan,4> moves{};
    int count{};
    void prepend(Plan plan);
};
struct Counts { int nodes{}, leaves{}, resolutions{}, cutoffs{}; };
struct Iteration {
    Counts counts;
    Line line;
    std::int64_t elapsed_us;
};
enum class Bound { exact, upper, lower };
struct Row { Plan plan; int score; Bound bound; };
struct Pair { int depth, completed; Row prior, alternative; };
struct Veto { Plan root, reply; };
struct Extension { int tested{}, lists{}, resolutions{}, wins{}, nonwins{}, pending{}, skipped{}; };
enum class Stop { none, work, clock, cancelled, unsupported };
enum class Selection { completed, last, fallback, refuted, partial };
enum class Verification { none, won, rejected };

struct Search {
    Stop stop{};
    Selection status{};
    Verification verification{};
    Counts counts;
    Extension extension;
    int prompts{}, choices{}, pruned{}, policy_choices{};
    int assumed[2][2]{}; // by owner, then promotion or Raise Dead
    std::vector<Iteration> iterations;
    std::vector<std::vector<Row>> tables;
    std::vector<Plan> started;
    std::vector<Veto> vetoes;
    std::optional<Pair> pair;
    Line selected;
    bool scored{};
};

Search search(const Board &root, const IdSupply &ids, const Limits &limits);
} // namespace dupre
