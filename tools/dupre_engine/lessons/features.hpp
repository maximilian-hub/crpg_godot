#pragma once

#include "board.hpp"
#include <algorithm>
#include <array>
#include <cstdlib>

namespace dupre::lesson {
// Ranks are oriented so the player choosing a move has pawns heading
// toward row zero. A file and its reflection must give identical features.
struct Pair {
    int king, piece;
    Type type;
};

struct Position {
    Pair us, them;
};

constexpr std::size_t width = 26;
using Features = std::array<int,width>;
constexpr Features scales = {3,3,7,7,7,7,7,1,1,1,1,1,1,8,8,8,8,6,6,7,7,7,7,1,1,7};

inline int distance(int a,int b) {
    return std::max(std::abs(row(a)-row(b)),std::abs(col(a)-col(b)));
}

inline int edge(int at) {
    const int r=row(at), c=col(at);
    return std::max({3-r,r-4,3-c,c-4});
}

inline bool major(Type t) { return t==Type::queen || t==Type::rook; }

// A geometric attack by the extra piece. The target is either the
// other piece or a king. Check both other blockers, taking account of
// the square vacated by the king during a hypothetical escape.
inline bool reach(Pair piece,int direction,int target,int other) {
    const int at=piece.piece;
    const int dr=row(target)-row(at), dc=col(target)-col(at);
    if (!dr && !dc) return false;
    switch (piece.type) {
    case Type::pawn: return dr==direction && std::abs(dc)==1;
    case Type::knight: return std::abs(dr*dc)==2;
    case Type::rook: if (dr && dc) return false; break;
    case Type::bishop: if (std::abs(dr)!=std::abs(dc)) return false; break;
    case Type::queen: if (dr && dc && std::abs(dr)!=std::abs(dc)) return false; break;
    default: return false;
    }
    const int step=8*((dr>0)-(dr<0))+(dc>0)-(dc<0);
    for (int i=at+step; i!=target; i+=step)
        if (i==other || i==piece.king) return false;
    return true;
}

// Count king moves that do not offer an immediate royal capture.
// This is only a feature. The variant allows attacked destinations.
inline int freedom(Pair mover,Pair threat,int direction) {
    int safe=0;
    for (int r=row(mover.king)-1; r<=row(mover.king)+1; ++r)
        for (int c=col(mover.king)-1; c<=col(mover.king)+1; ++c) {
            if (!inside(r,c)) continue;
            const int target=square(r,c);
            if (target==mover.king || target==mover.piece || distance(target,threat.king)<=1) continue;
            if (target==threat.piece || !reach(threat,direction,target,mover.piece)) ++safe;
        }
    return safe;
}

inline bool blocked(Pair who,Pair rival,int how) {
    const int next=who.piece+8*how;
    return next==who.king || next==rival.piece || next==rival.king;
}

inline Features measure(const Position &p) {
    const auto &a=p.us, &b=p.them;
    const int kk=distance(a.king,b.king);
    const int ax=distance(a.king,a.piece), ay=distance(a.king,b.piece);
    const int bx=distance(b.king,a.piece), by=distance(b.king,b.piece);
    const bool ours=bx==1 || reach(b,1,a.piece,a.king);
    const bool theirs=ay==1 || reach(a,-1,b.piece,b.king);
    const int own=freedom(a,b,1), enemy=freedom(b,a,-1);
    const bool white_pawn=a.type==Type::pawn, black_pawn=b.type==Type::pawn;
    const int goal=col(a.piece), threat=56+col(b.piece);
    return {{
        edge(a.king), edge(b.king), kk, ax, ay, bx, by,
        ax==1, by==1, ours && ax>1, theirs && by>1,
        kk==1 || reach(b,1,a.king,a.piece), kk==1 || reach(a,-1,b.king,b.piece),
        own, enemy, major(b.type) ? own : 0, major(a.type) ? enemy : 0,
        white_pawn ? 7-row(a.piece) : 0, black_pawn ? row(b.piece) : 0,
        white_pawn ? distance(a.king,goal) : 0, black_pawn ? distance(a.king,threat) : 0,
        white_pawn ? distance(b.king,goal) : 0, black_pawn ? distance(b.king,threat) : 0,
        white_pawn && blocked(a,b,-1), black_pawn && blocked(b,a,1),
        (int(major(a.type))-int(major(b.type)))*kk
    }};
}
} // namespace dupre::lesson
