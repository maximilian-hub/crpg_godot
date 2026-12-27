#pragma once

#include "search.hpp"
#include <algorithm>

namespace dupre::memo {
inline bool same(const Piece &a, const Piece &b) {
    return a.id==b.id && a.type==b.type && a.side==b.side && a.at==b.at &&
           a.max_hp==b.max_hp && a.hp==b.hp && a.power==b.power &&
           a.stun_timer==b.stun_timer && a.stunned==b.stunned && a.moved==b.moved &&
           a.cooldown==b.cooldown && a.scheduled==b.scheduled &&
           a.reset_pending==b.reset_pending && a.initial_pending==b.initial_pending &&
           a.grant_count==b.grant_count && std::equal(a.grants.begin(),a.grants.begin()+a.grant_count,
                                                      b.grants.begin());
}

// Compare the complete active state. No bytewise comparison of object
// padding or inactive piece slots. Refuse to interpret unsettled positions.
inline bool same_except_history(const Board &a, const Board &b) {
    if (a.result!=Result::ongoing || b.result!=Result::ongoing || a.defeats || b.defeats ||
        a.choice.kind!=Prompt::none || b.choice.kind!=Prompt::none || a.queued || b.queued ||
        a.passes || b.passes || a.actor!=b.actor || a.count!=b.count || a.cells!=b.cells ||
        a.cooldowns_disabled!=b.cooldowns_disabled || a.turn!=b.turn || a.next_id!=b.next_id ||
        a.sequence!=b.sequence || a.streams!=b.streams || a.mortar_count!=b.mortar_count)
        return false;
    for (int i=0;i<a.count;++i) if (!same(a.pieces[i],b.pieces[i])) return false;
    for (int i=0;i<2;++i) {
        const auto &x = a.stored[i], &y = b.stored[i];
        if (x.turns!=y.turns || x.piece.id!=y.piece.id || (x.piece.id && !same(x.piece,y.piece)))
            return false;
    }
    for (int i=0;i<a.mortar_count;++i) {
        const auto &x = a.mortars[i], &y = b.mortars[i];
        if (x.id!=y.id || x.owner!=y.owner || x.landing!=y.landing || x.anchor!=y.anchor)
            return false;
    }
    const auto &p = a.pursuit, &q = b.pursuit;
    if (p.sources!=q.sources || p.count!=q.count || p.marks!=q.marks || p.black_marks!=q.black_marks)
        return false;
    for (int i=0;i<p.count;++i) {
        const auto &x = p.shots[i], &y = q.shots[i];
        if (x.id!=y.id || x.owner!=y.owner || x.target!=y.target || x.due!=y.due ||
            x.at!=y.at || x.mortars_before!=y.mortars_before) return false;
    }
    return true;
}

inline bool strict(const History &a,const History &b) {
    return a.id==b.id && a.type==b.type && a.side==b.side && a.from==b.from && a.to==b.to;
}

// Only a two-rank record can affect en passant, including after a
// nonmoving ability. Retain both records in full whenever either
// could matter. The original history remains in both boards.
inline bool relevant(const History &h) {
    if (h.from >= absent || h.to >= absent) return !strict(h,History{});
    const int gap = row(h.to)-row(h.from);
    return gap == 2 || gap == -2;
}

inline bool interchangeable(const History &a, const History &b) {
    return (!relevant(a) && !relevant(b)) || strict(a,b);
}

// A slot index is a hint, never an equality proof. Use a stable
// little-endian fold so index conflicts do not depend on the platform.
inline std::uint64_t address(const Board &b, int ply, int left) {
    std::uint64_t index = (ply*8+left)*2 + static_cast<int>(b.actor);
    for (int row=0;row<64;row+=8) {
        std::uint64_t cells = 0;
        for (int col=0;col<8;++col)
            cells |= std::uint64_t(b.cells[row+col]) << (8*col);
        index = (index ^ cells) * 0x9e3779b97f4a7c15ULL;
    }
    for (int i=0;i<b.mortar_count;++i) index=index*67+b.mortars[i].anchor;
    for (int i=0;i<b.pursuit.count;++i) index=index*71+b.pursuit.shots[i].target;
    index ^= index >> 32;
    return index ^ (index >> 16);
}

struct Saved {
    Board board;
    Line line;
    int ply,left;
    Bound bound;
    bool usable(int lo,int hi) const {
        if (bound==Bound::exact) return true;
        return bound==Bound::lower ? line.score>=hi : line.score<=lo;
    }
};

struct Table {
    // No heap allocation for an early win, short proof or small limit.
    // Every lookup, value and move lives inside this one search request.
    static constexpr int capacity = 8192;
    static constexpr int min_left = 2;
    static constexpr Total warmup = 4096;
    struct Slot { std::uint64_t tag; int index; };
    std::vector<Slot> slots;
    std::vector<Saved> rows;
    static bool eligible(int ply,int left,Total work) {
        return ply>=2 && left>=min_left && work>=warmup;
    }

    const Saved *read(std::uint64_t tag,const Board &b,int ply,int left,int lo,int hi,Memo &m) {
        ++m.probes;
        if (slots.empty()) return nullptr;
        const auto &s = slots[tag%capacity];
        if (!s.index || s.tag!=tag) return nullptr;
        const Saved &e = rows[s.index-1];
        if (e.ply!=ply || e.left!=left || !interchangeable(e.board.last,b.last) ||
            !same_except_history(e.board,b)) return nullptr;
        ++m.matches;
        if (!e.usable(lo,hi)) return nullptr;
        if (e.bound==Bound::exact) ++m.exact;
        else if (e.bound==Bound::lower) ++m.lower;
        else ++m.upper;
        return &e;
    }

    void store(std::uint64_t tag,const Board &b,int ply,int left,Bound bound,const Line &line,Memo &m) {
        if (slots.empty()) {
            slots.resize(capacity);
            rows.reserve(capacity);
            m.bytes = rows.capacity()*sizeof(Saved)+slots.capacity()*sizeof(Slot);
        }
        auto &s = slots[tag%capacity];
        if (!s.index) {
            rows.push_back({b,line,ply,left,bound});
            s.index = static_cast<int>(rows.size());
            ++m.filled;
        } else {
            rows[s.index-1] = {b,line,ply,left,bound};
            ++m.replaced;
        }
        s.tag=tag;
    }
};
} // namespace dupre::memo
