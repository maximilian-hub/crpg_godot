#include "board.hpp"
#include <algorithm>
#include <cstdlib>

namespace dupre {
namespace {
struct Offset { int r, c; };
constexpr Offset knights[] = {{2,1},{2,-1},{-2,1},{-2,-1},{1,2},{-1,2},{1,-2},{-1,-2}};
constexpr Offset directions[] = {{-1,0},{1,0},{0,1},{0,-1},{-1,-1},{-1,1},{1,1},{1,-1}};

bool passant_file(const Board &b, const Piece &p, int file) {
    const History &h = b.last;
    if (h.from == absent || h.to != square(row(p.at), file) || std::abs(row(h.from) - row(h.to)) != 2)
        return false;
    const Piece *victim = b.at(h.to);
    return victim && victim->type == Type::pawn && victim->side != p.side && (!h.id || h.id == victim->id);
}

bool castle(const Board &b, const Piece &p, int corner) {
    const int rank = p.side == Side::white ? 7 : 0;
    if (p.moved || p.at != square(rank, 4)) return false;
    const Piece *rook = b.at(square(rank, corner));
    if (!rook || rook->type != Type::rook || rook->side != p.side || rook->moved) return false;
    for (int file = std::min(4, corner) + 1; file < std::max(4, corner); ++file)
        if (b.at(square(rank, file))) return false;
    return true;
}

// Preserve the core's asymmetric scan. Both sides ignore row 7 for
// establishing reach. Black also ignores file h, even though a summon
// can land there. A change in this rule belongs in the authority first.
int summon_rank(const Board &b, Side side) {
    const bool white = side == Side::white;
    int edge = white ? 8 : 0;
    for (int i = 0; i < b.count; ++i) {
        const Piece &ally = b.pieces[i];
        const int r = row(ally.at);
        if (ally.side != side || r == 7 || (!white && col(ally.at) == 7)) continue;
        edge = white ? std::min(edge, r) : std::max(edge, r);
    }
    return edge;
}

// All consumers use the same order. Returning true stops at a witness,
// which avoids allocating a full list to check a pass or a submitted move.
template <class Visit>
bool visit_as(const Board &b, const Piece &p, Type type, Visit visit) {
    if (p.side != b.actor || p.stunned || p.hp == 0) return false;
    const int r = row(p.at), c = col(p.at);
    const bool white = p.side == Side::white;
    auto move = [&](Square to) { return visit(Action{p.id, p.at, to, p.side, Kind::move}); };
    auto ability = [&](Square to) { return visit(Action{p.id, p.at, to, p.side, Kind::ability}); };
    auto jump = [&](int x, int y) {
        if (!inside(x, y)) return false;
        const Piece *other = b.at(square(x, y));
        return (!other || other->side != p.side) && move(square(x, y));
    };
    switch (type) {
    case Type::pawn:
    case Type::slime_pawn:
    case Type::bone: {
        const int dr = white ? -1 : 1;
        const int next = r + dr;
        if (!inside(next, c)) return false;
        if (!b.at(square(next, c))) {
            if (move(square(next, c))) return true;
            const int two = next + dr;
            if (type == Type::pawn && !p.moved && inside(two, c) &&
                !b.at(square(two, c)) && move(square(two, c))) return true;
        }
        for (int file : {c - 1, c + 1}) {
            if (!inside(next, file)) continue;
            const Square to = square(next, file);
            const Piece *other = b.at(to);
            const bool capture = other ? other->side != p.side : type == Type::pawn && passant_file(b, p, file);
            if (capture && move(to)) return true;
        }
        return false;
    }
    case Type::knight:
        for (Offset d : knights) if (jump(r + d.r, c + d.c)) return true;
        return false;
    case Type::rook:
    case Type::bishop:
    case Type::queen:
        for (int i = type == Type::bishop ? 4 : 0; i < (type == Type::rook ? 4 : 8); ++i) {
            const Offset d = directions[i];
            for (int x = r + d.r, y = c + d.c; inside(x, y); x += d.r, y += d.c) {
                const Square to = square(x, y);
                const Piece *other = b.at(to);
                if ((!other || other->side != p.side) && move(to)) return true;
                if (other) break;
            }
        }
        return false;
    case Type::slime: {
        const auto &cargo = b.cargo(p.side);
        if (cargo.piece.id) {
            // A full Slime cannot move or castle. Spit Out ignores cooldown,
            // but only a forced prompt can release cargo after the timer expires.
            if (!cargo.turns) return false;
            std::array<Square, 9> targets{};
            const int count = vacancies(b,p.at,targets);
            for (int i = 0; i < count; ++i) if (ability(targets[i])) return true;
            return false;
        }
        [[fallthrough]];
    }
    case Type::minotaur:
    case Type::wraith:
    case Type::quarterly:
    case Type::arakne:
    case Type::classic:
    case Type::cannon:
    case Type::necromancer:
        // HP-based combat permits moving into attacks and castling through them.
        for (int x = r - 1; x <= r + 1; ++x) {
            for (int y = c - 1; y <= c + 1; ++y) {
                // Efficiency may strike a neighboring ally, never the caller.
                if (type == Type::quarterly && inside(x,y) && square(x,y) != p.at) {
                    const Piece *ally = b.at(square(x,y));
                    if (ally && ally->side == p.side && move(ally->at)) return true;
                }
                if (jump(x, y)) return true;
                if (p.type != Type::arakne || !inside(x,y) || b.at(square(x,y))) continue;
                // The four diagonals follow each empty first landing in core order.
                for (int i = 4; i < 8; ++i) {
                    const int u = x + directions[i].r, v = y + directions[i].c;
                    if (!inside(u,v)) continue;
                    const Square to = square(u,v);
                    if ((!b.at(to) || to == p.at) &&
                        visit(Action{p.id, p.at, to, p.side, Kind::move, square(x,y)})) return true;
                }
            }
        }
        if (castle(b, p, 0) && move(square(r, 2))) return true;
        if (castle(b, p, 7) && move(square(r, 6))) return true;
        if (!b.cooldowns_disabled && (p.cooldown || p.reset_pending)) return false;
        if (type == Type::minotaur) {
            for (int i = 0; i < 4; ++i) {
                const auto d = directions[i];
                const Square target = charge_target(b,p.at,d.r,d.c);
                if (target != absent && ability(target)) return true;
            }
        } else if (type == Type::wraith) {
            const Id blocked = b.pursuit.protected_target(p.side);
            for (Square sq = 0; sq < 64; ++sq) {
                const Piece *target = b.at(sq);
                if (target && target->hp && target->side != p.side && target->id != blocked &&
                    ability(sq)) return true;
            }
        } else if (type == Type::slime) {
            for (int x = r-1; x <= r+1; ++x)
                for (int y = c-1; y <= c+1; ++y) {
                    if (!inside(x,y)) continue;
                    const auto *target = b.at(square(x,y));
                    if (target && !king(target->type) && ability(target->at)) return true;
                }
        } else if (type == Type::quarterly) {
            // Targets follow insertion order, even after a piece has moved.
            for (int i = 0; i < b.count; ++i) {
                const auto &ally = b.pieces[i];
                if (ally.side == p.side && ally.id != p.id && ability(ally.at)) return true;
            }
        } else if (p.type == Type::arakne) {
            for (int x = r - 1; x <= r + 1; ++x) {
                for (int y = c - 1; y <= c + 1; ++y) {
                    if (!inside(x,y)) continue;
                    const Piece *target = b.at(square(x,y));
                    if (target && target->side != p.side && ability(target->at)) return true;
                }
            }
        } else if (p.type == Type::cannon) {
            // A 2x2 shot uses its top-left anchor, occupied or empty.
            for (int x = std::max(0, r - 5); x <= std::min(6, r + 5); ++x)
                for (int y = std::max(0, c - 5); y <= std::min(6, c + 5); ++y)
                    if (ability(square(x, y))) return true;
        } else if (p.type == Type::necromancer) {
            const int edge = summon_rank(b, p.side);
            for (int x = white ? edge : 0; x <= (white ? 7 : edge); ++x)
                for (int y = 0; y < 8; ++y)
                    if (!b.at(square(x, y)) && ability(square(x, y))) return true;
        }
        return false;
    }
    return false;
}

template <class Visit>
bool visit_piece(const Board &b, const Piece &p, Visit visit) {
    if (visit_as(b,p,p.type,visit)) return true;
    for (int i = 0; i < p.grant_count; ++i)
        if (visit_as(b,p,p.grants[i],visit)) return true;
    return false;
}

bool active(const Board &b) { return b.result == Result::ongoing && b.choice.kind == Prompt::none; }

template <class Visit>
bool visit_all(const Board &b, Visit visit) {
    if (!active(b)) return false;
    for (Square sq = 0; sq < 64; ++sq)
        if (const Piece *p = b.at(sq); p && visit_piece(b, *p, visit)) return true;
    return false;
}
} // namespace

// A real pawn may also jump, slide or change files via a grant. A piece
// with granted pawn movement can enter the empty square without taking.
bool en_passant(const Board &b, const Piece &p, Square to) {
    return p.type == Type::pawn && !b.at(to) && std::abs(col(p.at)-col(to)) == 1 &&
           row(to)-row(p.at) == (p.side == Side::white ? -1 : 1) && passant_file(b,p,col(to));
}

void generate(const Board &b, Actions &out) {
    out.clear();
    visit_all(b, [&](Action a) { out.push_back(a); return false; });
}

bool has_action(const Board &b) {
    if (!active(b)) return false;
    // Only existence matters for a forced pass. Use the dense piece list
    // without changing the square order used for actual move generation.
    for (int i = 0; i < b.count; ++i)
        if (visit_piece(b,b.pieces[i],[](Action) { return true; })) return true;
    return false;
}

bool legal(const Board &b, Action a) {
    if (!active(b) || a.from >= 64 || a.to >= 64) return false;
    const Piece *p = b.at(a.from);
    return p && p->id == a.id && visit_piece(b, *p, [&](Action candidate) { return a == candidate; });
}
Byte vacancies(const Board &b, Square death, std::array<Square, 9> &out) {
    Byte n = 0;
    if (death >= 64) return n;
    for (int x = row(death) - 1; x <= row(death) + 1; ++x) {
        for (int y = col(death) - 1; y <= col(death) + 1; ++y) {
            if (inside(x, y) && square(x, y) != death && !b.at(square(x, y))) out[n++] = square(x, y);
        }
    }
    return n;
}

Byte raise_targets(const Board &b, Square death, std::array<Square, 9> &out) {
    if (death >= 64) return 0;
    Byte n = vacancies(b,death,out);
    if (!b.at(death)) out[n++] = death;
    return n;
}
} // namespace dupre
