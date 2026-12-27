#pragma once

// Offline Classic king and one ordinary extra piece per side. The three-piece
// domain remains the boundary after an exchange. There are no check rules.
#include "classic.hpp"
#include <array>
#include <cstdlib>
#include <utility>

namespace dupre::four {
using ending::Key;
using ending::Value;
using ending::invalid;
using ending::strip;

constexpr std::array<Type,5> kinds{Type::queen,Type::rook,Type::bishop,Type::knight,Type::pawn};
constexpr const char *names[] = {"QQ","QR","QB","QN","RR","RB","RN","BB","BN","NN",
                                 "QP","RP","BP","NP","PP"};
constexpr int groups = 15;
constexpr Key officer = 64*strip;

inline int order(Type t) {
    switch (t) {
        case Type::queen: return 0;
        case Type::rook: return 1;
        case Type::bishop: return 2;
        case Type::knight: return 3;
        case Type::pawn: return 4;
        default: return -1;
    }
}

struct Family {
    int id;
    constexpr bool race() const { return id==14; }
    constexpr bool pawn() const { return id>=10; }
    constexpr Key block() const { return !pawn() ? 10*officer : race() ? strip : officer; }
    constexpr Key layers() const { return !pawn() ? 1 : race() ? 24*48 : 24; }
    constexpr Key size() const { return layers()*block(); }

    std::pair<Type,Type> extras() const {
        if (pawn()) return {kinds[id-10],Type::pawn};
        int x=0,y=id;
        while (y>=4-x) { y-=4-x; ++x; }
        return {kinds[x],kinds[x+y]};
    }
};

struct Index {
    int family = -1;
    Key key = 0;
};

// Side to play belongs to the position. Its value is invariant under a
// simultaneous swap of colors and reversal of ranks.
inline Index locate(const Board &b) {
    if (b.count!=4 || b.result!=Result::ongoing || b.choice.kind!=Prompt::none ||
        b.defeats || b.queued || b.passes || b.mortar_count || b.pursuit.count ||
        b.stored[0].piece.id || b.stored[1].piece.id) return {};
    int kings[2]{-1,-1},types[2]{-1,-1},units[2]{-1,-1};
    for (int i=0;i<4;++i) {
        const Piece &p=b.pieces[i];
        if (p.stunned || p.stun_timer || p.hp!=1 || p.max_hp!=1 || p.power!=1 ||
            p.grant_count || p.cooldown || p.reset_pending || p.initial_pending ||
            p.scheduled || p.at>=64 || b.at(p.at)!=&p) return {};
        const int side=static_cast<int>(p.side);
        if (p.type==Type::classic) {
            if (!p.moved || kings[side]>=0) return {};
            kings[side]=p.at;
        } else {
            if (units[side]>=0) return {};
            if (p.type==Type::pawn && (!p.moved || p.at<8 || p.at>=56)) return {};
            units[side]=p.at;
            types[side]=order(p.type);
        }
    }
    if (kings[0]<0 || kings[1]<0 || types[0]<0 || types[1]<0) return {};
    // No double-step occurs inside the graph. Exclude even a potentially
    // available en passant right on entry, including a missing previous id.
    if (types[0]==4 && types[1]==4 && b.last.from<64 && b.last.to<64 &&
        std::abs(row(b.last.from)-row(b.last.to))==2 &&
        (b.last.to==units[0] || b.last.to==units[1])) return {};
    const bool other=types[0]>types[1];
    const int lhs=types[other],rhs=types[!other];
    const int flip=other ? 56 : 0;
    int a=kings[other]^flip, d=kings[!other]^flip;
    int x=units[other]^flip, y=units[!other]^flip;
    int f,band;
    if (rhs!=4) {
        f=lhs*(9-lhs)/2+rhs-lhs;
        // A triangle of ten squares for the second piece. Diagonal
        // positions occur twice in some orbits and are checked both ways.
        int r=y/8,c=y%8;
        if (r>3) { r=7-r; a^=56; d^=56; x^=56; }
        if (c>3) { c=7-c; a^=7; d^=7; x^=7; }
        if (r<c) {
            std::swap(r,c);
            auto transpose=[](int v){return v%8*8+v/8;};
            a=transpose(a); d=transpose(d); x=transpose(x);
        }
        band=(r*(r+1)/2+c)*64+x;
    } else if (lhs!=4) {
        f=10+lhs;
        if (y%8>3) { a^=7; d^=7; x^=7; y^=7; }
        band=((6-y/8)*4+y%8)*64+x;
    } else {
        // White advances up the board, Black down. A non-capturing
        // pawn move always goes to a strictly earlier solved layer.
        f=14;
        if (x%8>3) { a^=7; d^=7; x^=7; y^=7; }
        band=((x/8-1)*4+x%8)*48+(6-y/8)*8+y%8;
    }
    const int turn=(b.actor==Side::black)!=other;
    return {f,band*strip+Key((64*a+d)*2+turn)};
}
} // namespace dupre::four
