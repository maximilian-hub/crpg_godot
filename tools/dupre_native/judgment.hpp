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
};

bool attacks(const Board &b, const Piece &p, Square target);
int evaluate(const Board &b, Side perspective, int ply);
int priority(const Board &b, Action a);
std::vector<Ranked> rank(const Board &b, const Actions &legal);
const Piece *threatened(const Board &b);
bool candidate(const Board &b, Action action, const Piece &victim);
double raise_score(const Board &b, Square target);
Command policy(const Board &b);
} // namespace dupre
