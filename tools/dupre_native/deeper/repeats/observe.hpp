#pragma once

// Offline only. Measure repetitions on an unmodified traversal. No move,
// score, preference or branch decision ever flows back to the engine.
#include "search.hpp"
#include <algorithm>
#include <cassert>
#include <cstdlib>
#include <functional>
#include <iostream>
#include <string_view>

namespace dupre::repeat {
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

// Diagnostic alternative only. The current native passant test always
// requires two ranks, even after a non-pawn move. Abilities need not
// overwrite last. Retain every two-rank record, even when unusable now.
inline bool two_rows(const History &h) {
    return h.from!=absent && h.to!=absent && std::abs(row(h.from)-row(h.to))==2;
}

struct Entry {
    Board board;
    int ply{},left{},value{};
    Bound bound{};
    bool usable(int lo,int hi) const {
        return bound==Bound::exact || (bound==Bound::lower ? value>=hi : value<=lo);
    }
};

struct Counts {
    Total matches{}, usable{}, credited{}, work{};
    bool covered = false;
    void report() const {
        std::cerr << "[" << matches << "," << usable << "," << credited << "," << work << "]";
    }
};

struct Census {
    static constexpr size_t capacity = 8192;
    std::vector<Entry> slots;
    Counts direct{}, relaxed{};
    Total probes{};
    Census() : slots(capacity) {}
    Entry &slot(const Board &b,int ply,int left) {
        // Index collisions only evict another position. Every candidate
        // must pass complete equality after indexing.
        const auto bytes = std::string_view(reinterpret_cast<const char *>(b.cells.data()),b.cells.size());
        size_t key = std::hash<std::string_view>{}(bytes);
        key += 131*ply + 521*left + static_cast<int>(b.actor);
        for (int i=0;i<b.mortar_count;++i) key = key*67+b.mortars[i].anchor;
        for (int i=0;i<b.pursuit.count;++i) key = key*71+b.pursuit.shots[i].target;
        return slots[key%capacity];
    }
    void report() const {
        std::cerr << "{\"bytes\":" << capacity*sizeof(Entry) << ",\"probes\":" << probes << ",\"strict\":";
        direct.report();
        std::cerr << ",\"relaxed\":";
        relaxed.report();
        std::cerr << "}\n";
    }
};

struct Record {
    Census &stats;
    const Board &board;
    const Total &work;
    const Total start;
    int ply,left,lo,hi;
    Entry *entry = nullptr;
    bool direct = false, relaxed = false;
    static bool visit(Counts &counts,bool compatible) {
        ++counts.matches;
        if (!compatible) return false;
        ++counts.usable;
        if (counts.covered) return false;
        ++counts.credited;
        counts.covered = true;
        return true;
    }
    Record(Census &c,const Board &b,int depth,int remaining,int lower,int upper,const Total &cost)
        : stats(c),board(b),work(cost),start(cost),ply(depth),left(remaining),lo(lower),hi(upper) {
        if (ply<2) return; // keep root accounting and direct reply veto discovery
        assert(left>0 && b.result==Result::ongoing && !b.passes && !b.queued && !b.defeats &&
               b.choice.kind==Prompt::none);
        ++stats.probes;
        entry = &stats.slot(b,ply,left);
        if (entry->left!=left || entry->ply!=ply || !same_except_history(entry->board,b)) return;
        const bool valid = entry->usable(lo,hi);
        const History &h = entry->board.last;
        const bool identical = strict(h,b.last);
        if (identical) direct = visit(stats.direct,valid);
        if (identical || (!two_rows(h) && !two_rows(b.last))) relaxed = visit(stats.relaxed,valid);
    }
    void close(int score) {
        if (!entry) return;
        if (direct) { stats.direct.work+=work-start; stats.direct.covered=false; }
        if (relaxed) { stats.relaxed.work+=work-start; stats.relaxed.covered=false; }
        const Bound bound = score<=lo ? Bound::upper : score>=hi ? Bound::lower : Bound::exact;
        *entry = Entry{board,ply,left,score,bound};
    }
};
} // namespace dupre::repeat
