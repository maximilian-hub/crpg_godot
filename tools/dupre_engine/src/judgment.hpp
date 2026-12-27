#pragma once

#include "resolve.hpp"

namespace dupre {
constexpr int victory = 1000000;
constexpr bool won(Result r, Side side) {
    return r == (side == Side::white ? Result::white : Result::black);
}

struct Ranked {
    Action action;
    int index, category, priority;
    int bias{};
};

// Moves sharing a color, kind, origin and target may share an ordering
// preference. This table contains no scores or executable commands.
// Every route, including each Skitter path, is still generated and scored.
struct CutHistory {
    std::array<std::int16_t,2*2*64*64> values{};
    static int key(Action a) {
        return (((static_cast<int>(a.side)*2+static_cast<int>(a.kind))*64+a.from)*64+a.to);
    }
    int bias(Action a) const { return values[key(a)]; }
    void adjust(Action a, int depth, bool cut) {
        auto &cell = values[key(a)];
        constexpr int limit = 2048;
        const int weight = 4*depth*depth;
        const int delta = weight*(cut ? limit-cell : -limit-cell)/limit;
        cell += delta;
    }
};

bool attacks(const Board &b, const Piece &p, Square target);
int evaluate(const Board &b, Side perspective, int ply);
bool grant_at_ceiling(const Board &prompt, const Board &after);
std::vector<Ranked> rank(const Board &b, const Actions &legal, const CutHistory *pattern = nullptr);
inline bool earlier(const Ranked &a, const Ranked &b) {
        if (a.priority != b.priority) return a.priority > b.priority;
        return a.bias != b.bias ? a.bias > b.bias : a.index < b.index;
}
void rank_into(const Board &b, const Actions &legal, const CutHistory *pattern,
               std::vector<Ranked> &result, bool first_only = false);
// Possible damage, never a score. Pointers refer to the unchanged parent.
struct WinScreen {
    const Piece *target{};
    const Wraith *shot{};
    int blasts{};
    bool needs_mark{}, passes{};
    const Piece *rage{};
};
// Precompute the Wraith-specific part of ordering once per position.
struct OrderHints {
    WinScreen impact{};
    const Wraith *contact{};
    bool needs_earlier{};
};
OrderHints order_hints(const Board &b);
int priority(const Board &b, Action a, const OrderHints &hints);
WinScreen threatened(const Board &b);
bool candidate(const Board &b, Action action, const WinScreen &test);
double raise_score(const Board &b, Square target);
Command policy(const Board &b);
} // namespace dupre
