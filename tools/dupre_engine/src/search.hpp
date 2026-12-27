#pragma once

#include "judgment.hpp"
#include <atomic>
#include <chrono>
#include <optional>

namespace dupre {
using Clock = std::chrono::steady_clock;
constexpr int max_depth = 20;
using Total = std::int64_t;
struct Limits {
    bool witness = true;
    bool offline_wraith = false;
    bool retained_wins = false;
    std::optional<Action> opening; // Preference only, never a score
    // Only primary routes from earlier visits to this exact public root.
    // Keep duplicates, so unused and less frequent routes can go first.
    std::array<Action,12> tried{};
    int visits = 0;
    bool exact_roots = false; // CLI diagnostic only
    int depth = 3, work = -1;
    int target = 0; // optional soft resolution goal, zero to disable
    int pace_from = 5; // first completed iteration eligible for a forecast stop
    Clock::time_point deadline = Clock::time_point::max();
    const std::atomic<bool> *cancel = nullptr;
    std::atomic<bool> *searched = nullptr;
};

struct Plan {
    Action action{};
    std::optional<Type> promotion;
    std::optional<Type> grant{};
    bool operator==(const Plan &p) const {
        return action == p.action && promotion == p.promotion && grant == p.grant;
    }
};

// The extra entry can only be a resolved terminal witness.
struct Line {
    int score{};
    std::array<Plan,max_depth+1> moves{};
    int count{};
    void prepend(Plan plan);
};
struct Counts { Total nodes{}, leaves{}, resolutions{}, cutoffs{}; };
struct Iteration {
    Counts counts;
    Line line;
    std::int64_t elapsed_us;
    Total checks, wins, skipped;
};
enum class Bound { exact, upper, lower };
struct Row { Plan plan; int score; Bound bound; };
struct Pair { int depth, completed; Row prior, alternative; };
struct Veto { Plan root, reply; };
struct Extension { Total tested{}, lists{}, resolutions{}, wins{}, nonwins{}, pending{}, skipped{}; };
enum class Stop { none, work, clock, cancelled, unsupported };
enum class Selection { completed, last, fallback, refuted, partial };
enum class Verification { none, won, rejected, retained_win, reply_win, strategy_win, tablebase, longest_defense };
// An empty finish means the opponent lost on the defense itself.
struct WinningReply { Action defense; std::optional<Action> finish; };

struct ReplyCounts {
    Total probes{}, matches{}, early_cuts{}, generated{}, ranked{};
};

struct Memo {
    Total probes{}, matches{}, exact{}, lower{}, upper{}, filled{}, replaced{}, bytes{};
};

struct Search {
    Memo memo{};
    ReplyCounts replies{};
    Total variation_work{};
    int variation_probes{};
    bool varied{}, variation_limited{};
    Total scouts{}, retries{}, retry_work{};
    Stop stop{};
    Selection status{};
    Verification verification{};
    Counts counts;
    Extension extension;
    Total replay_work{};
    std::vector<WinningReply> proof;
    Total strategy_work{};
    Total defense_work{};
    std::vector<int> force, delay;
    std::vector<int> strategy;
    Total estimate{}; // nonzero only when we stop between full iterations
    Total prompts{}, choices{}, pruned{}, policy_choices{};
    Total grant_prompts{}, grant_answers{}, grant_pruned{}, grant_skips{};
    Total assumed[2][5]{}; // owner, then Prompt minus one
    std::vector<Iteration> iterations;
    std::vector<std::vector<Row>> tables;
    std::vector<Plan> started;
    std::vector<Veto> vetoes;
    std::optional<Pair> pair;
    Line selected;
    bool scored{};
    bool book{};
    int distance{};
    std::vector<Row> solution;
};

Search search(const Board &root, const IdSupply &ids, const Limits &limits);
} // namespace dupre
