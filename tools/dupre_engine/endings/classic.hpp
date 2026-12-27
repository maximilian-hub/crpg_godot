#pragma once

#include "board.hpp"
#include <cstdint>

namespace dupre::ending {
// The extra piece always plays as White. Keys are direct indexes into
// an unpacked diagnostic table. Invalid overlapping squares have no data.
using Key = std::uint32_t;
using Value = std::int8_t;
constexpr Value invalid = -128;
constexpr Key strip = 64 * 64 * 2;
// Bare, Q/R/B/N, moved pawn, initial pawn, rights with rook on a1/h1.
constexpr Key count = (1 + 4 * 64 + 48 + 8 + 2) * strip;

inline Key index(const Board &b) {
    if (b.result != Result::ongoing || b.choice.kind != Prompt::none || b.defeats ||
        b.count < 2 || b.count > 3 || b.queued || b.passes || b.mortar_count ||
        b.pursuit.count || b.stored[0].piece.id || b.stored[1].piece.id)
        return count;
    const Piece *kings[2]{}, *unit = nullptr;
    for (int i = 0; i < b.count; ++i) {
        auto &p = b.pieces[i];
        if (p.stunned || p.stun_timer || p.power != 1 || p.max_hp != 1 || p.hp != 1 ||
            p.grant_count || p.cooldown || p.reset_pending || p.initial_pending || p.scheduled ||
            p.at >= 64 || b.at(p.at) != &p) return count;
        if (p.type == Type::classic) kings[static_cast<int>(p.side)] = &p;
        else unit = &p;
    }
    if (!kings[0] || !kings[1] || (b.count == 3 && !unit)) return count;
    const bool flip = unit && unit->side == Side::black;
    const int mask = flip ? 56 : 0;
    const Piece &own = *kings[flip];
    const auto a = own.at ^ mask, d = kings[!flip]->at ^ mask;
    int band = 0;
    if (unit) {
        const auto sq = unit->at ^ mask;
        switch (unit->type) {
            case Type::queen: band = 1 + sq; break;
            case Type::rook:
                band = 65 + sq;
                if (!own.moved && !unit->moved && a == 60 && (sq == 56 || sq == 63))
                    band = 313 + (sq == 63);
                break;
            case Type::bishop: band = 129 + sq; break;
            case Type::knight: band = 193 + sq; break;
            case Type::pawn:
                if (sq < 8 || sq >= 56 || (!unit->moved && sq < 48)) return count;
                band = unit->moved ? 257 + sq - 8 : 305 + sq - 48;
                break;
            default: return count;
        }
    }
    return band * strip + (a * 64 + d) * 2 + ((b.actor == Side::black) != flip);
}
} // namespace dupre::ending
