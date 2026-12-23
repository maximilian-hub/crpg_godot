#include "judgment.hpp"
#include <algorithm>
#include <cmath>

namespace dupre {
namespace {
int material(Type type) {
    switch (type) {
    case Type::rook: return 5;
    case Type::queen: return 9;
    case Type::knight:
    case Type::bishop: return 3;
    default: return 1;
    }
}

// Attack geometry includes defended squares. In a projection the old origin
// is empty, and a newly summoned pawn may interrupt a ray.
bool geometry(const Board &b, const Piece &p, Square from, Square to, Square blocker = absent) {
    if (p.stunned || !p.hp || from == to) return false;
    const int dr = row(to) - row(from), dc = col(to) - col(from);
    const int x = std::abs(dr), y = std::abs(dc);
    switch (p.type) {
    case Type::pawn:
    case Type::bone: return dr == (p.side == Side::white ? -1 : 1) && y == 1;
    case Type::knight: return x * y == 2;
    case Type::rook: if (x && y) return false; break;
    case Type::bishop: if (x != y) return false; break;
    case Type::queen: if (x && y && x != y) return false; break;
    default: return std::max(x,y) == 1;
    }
    const int step = ((dr > 0) - (dr < 0)) * 8 + (dc > 0) - (dc < 0);
    for (int i = from + step; i != to; i += step)
        if (i == blocker || (i != p.at && b.at(i))) return false;
    return true;
}

bool attacked(const Board &b, const Piece &victim) {
    for (int i = 0; i < b.count; ++i) {
        const Piece &p = b.pieces[i];
        if (p.side != victim.side && attacks(b,p,victim.at)) return true;
    }
    return false;
}

int shields(const Board &b, const Piece &caller, Square to) {
    int prevented = 0;
    for (int i = 0; i < b.count; ++i) {
        const Piece &p = b.pieces[i];
        if (p.side != caller.side && attacks(b,p,caller.at) && !geometry(b,p,p.at,caller.at,to))
            ++prevented;
    }
    return prevented;
}

bool cannon_pressure(const Board &b, Action a) {
    double value = 0.2;
    for (int delta : {0,1,8,9}) {
        const Piece *p = b.at(a.to + delta);
        if (!p) continue;
        if (king(p->type) && p->side != a.side) return true;
        double v = king(p->type) ? 20 : material(p->type);
        if (p->hp <= 1) v *= 1.25;
        value += p->side != a.side ? v : -v * 1.5;
    }
    return value >= 8;
}

int category(const Board &b, Action a) {
    const Piece &p = *b.at(a.from);
    const Piece *target = b.at(a.to);
    const bool summon = a.kind == Kind::ability && p.type == Type::necromancer;
    if (a.kind == Kind::ability && p.type == Type::cannon) return cannon_pressure(b,a);
    Piece projected = p;
    if (summon) {
        if (row(a.to) == (a.side == Side::white ? 0 : 7) || target) return 0;
        if (shields(b,p,a.to)) return 1;
        projected.type = Type::bone;
        projected.at = a.to;
    } else if (target && target->side != p.side) {
        if (!king(target->type)) return 2;
        return p.power >= target->hp ? 4 : 3;
    }
    for (int i = 0; i < b.count; ++i) {
        const Piece &other = b.pieces[i];
        if (other.side == p.side || &other == target) continue;
        if ((material(other.type) >= 5 || (summon && king(other.type))) &&
            geometry(b,projected,a.to,other.at)) return 1;
    }
    return 0;
}
} // namespace

bool attacks(const Board &b, const Piece &p, Square target) {
    return geometry(b,p,p.at,target);
}

int evaluate(const Board &b, Side perspective, int ply) {
    if (b.result == Result::draw) return 0;
    if (b.result != Result::ongoing) return won(b.result,perspective) ? victory - ply : ply - victory;
    int total = 0;
    for (int i = 0; i < b.count; ++i) {
        const Piece &p = b.pieces[i];
        const int value = king(p.type) ? 50*p.hp - 10*attacked(b,p) : 10*material(p.type);
        total += p.side == perspective ? value : -value;
    }
    return total;
}

int priority(const Board &b, Action a) {
    const Piece *target = b.at(a.to);
    if (target && target->side != a.side)
        return king(target->type) ? 10000 : 1000 + material(target->type);
    return a.kind == Kind::ability ? 500 : 0;
}

std::vector<Ranked> rank(const Board &b, const Actions &legal) {
    std::vector<Ranked> result;
    result.reserve(legal.size());
    for (Action a : legal) {
        const int c = category(b,a);
        result.push_back({a,static_cast<int>(result.size()),c,10000*c + priority(b,a)});
    }
    std::sort(result.begin(),result.end(),[](const Ranked &a, const Ranked &b) {
        return a.priority != b.priority ? a.priority > b.priority : a.index < b.index;
    });
    return result;
}

const Piece *threatened(const Board &b) {
    if (b.choice.kind != Prompt::none || b.result != Result::ongoing) return nullptr;
    for (int i = 0; i < b.count; ++i) {
        const Piece &k = b.pieces[i];
        if (k.side == b.actor || !king(k.type)) continue;
        for (int j = 0; j < b.count; ++j) {
            const Piece &p = b.pieces[j];
            if (p.side == b.actor && p.power >= k.hp && attacks(b,p,k.at)) return &k;
        }
        break;
    }
    return nullptr;
}

bool candidate(const Board &b, Action a, const Piece &k) {
    return a.kind == Kind::move && a.to == k.at && b.at(a.from)->power >= k.hp;
}

double raise_score(const Board &b, Square to) {
    const Piece &p = *b.find(b.choice.caller);
    if (row(to) == (p.side == Side::white ? 0 : 7) || b.at(to)) return -100000;
    double value = 1 + 25*shields(b,p,to);
    bool enemy = false, defended = false;
    for (int i = 0; i < b.count; ++i) {
        const Piece &other = b.pieces[i];
        if (!attacks(b,other,to)) continue;
        if (other.side == p.side) defended = true;
        else enemy = true;
    }
    if (enemy && !defended) value -= 6;
    const int advance = p.side == Side::white ? 7-row(to) : row(to);
    value += advance * 0.08 + (3.5 - std::abs(col(to) - 3.5)) * 0.04;
    return value;
}

Command policy(const Board &b) {
    Command cmd;
    cmd.answer = b.choice.kind;
    cmd.promotion = Type::queen;
    if (cmd.answer == Prompt::raise_dead) {
        double best = -1e9;
        for (int i = 0; i < b.choice.count; ++i) {
            const Square to = b.choice.targets[i];
            const double value = raise_score(b,to);
            if (value > best) {
                best = value;
                cmd.target = to;
            }
        }
    }
    return cmd;
}
} // namespace dupre
