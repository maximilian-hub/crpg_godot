#pragma once

#include "features.hpp"
#include "weights.hpp"
#include "judgment.hpp"

namespace dupre::lesson {
inline bool ordinary(Type t) {
    return t==Type::pawn || t==Type::knight || t==Type::bishop || t==Type::rook || t==Type::queen;
}

// Deliberately narrow. No castling, double steps, active effects, or
// movement grants. The full rules engine still chooses the legal moves.
inline bool position(const Board &b,Position &p) {
    if (b.count!=4 || b.choice.kind!=Prompt::none || b.defeats || b.passes ||
        b.result!=Result::ongoing || b.queued || b.mortar_count || b.pursuit.present() ||
        b.pursuit.count || b.stored[0].piece.id || b.stored[1].piece.id) return false;
    if (b.last.id && (b.last.from>=absent || b.last.to>=absent ||
        std::abs(row(b.last.from)-row(b.last.to))==2)) return false;
    int kings[2]{},extras[2]{};
    const int flip=b.actor==Side::white ? 0 : 56;
    for (int i=0;i<b.count;++i) {
        const auto &v=b.pieces[i];
        if (!v.moved || v.hp!=1 || v.power!=1 || v.max_hp!=1 || v.grant_count || v.scheduled ||
            v.cooldown || v.stunned || v.stun_timer || v.reset_pending || v.initial_pending) return false;
        const int side=static_cast<int>(v.side);
        auto &q=v.side==b.actor ? p.us : p.them;
        if (v.type==Type::classic) {
            if (++kings[side]!=1) return false;
            q.king=v.at^flip;
        } else {
            if (!ordinary(v.type) || ++extras[side]!=1) return false;
            q.type=v.type;
            q.piece=v.at^flip;
        }
    }
    return kings[0]==1 && kings[1]==1 && extras[0]==1 && extras[1]==1;
}

inline bool project(const Board &b,const Action &move,Position &p) {
    if (move.kind!=Kind::move || move.via!=absent || b.at(move.to) || move.side!=b.actor) return false;
    const int flip=b.actor==Side::white ? 0 : 56;
    const int from=move.from^flip, to=move.to^flip;
    if (from==p.us.king) {
        if (distance(from,to)!=1) return false;
        p.us.king=to;
    } else if (from==p.us.piece) {
        if (p.us.type==Type::pawn && (row(to)==0 || to!=from-8)) return false;
        p.us.piece=to;
    } else return false;
    return true;
}

constexpr int bound() {
    int n=0;
    for (std::size_t i=0;i<width;++i)
        n+=scales[i]*(weights[i]<0 ? -weights[i] : weights[i]);
    return n;
}
static_assert(bound()>0 && bound()<10000000);
inline int priority(const Position &p) {
    const auto values=measure(p);
    int answer=0;
    for (std::size_t i=0;i<width;++i) answer+=values[i]*weights[i];
    return answer;
}

inline void order(const Board &b,std::vector<Ranked> &sequence) {
    Position p{};
    if (!position(b,p)) return;
    // Freeze the exact positions of all captures and promotions. Order
    // eligible moves only, with the old order as the final tie breaker.
    struct Option { Ranked move; int rank; };
    std::vector<Option> options;
    std::vector<std::size_t> slots;
    for (std::size_t i=0;i<sequence.size();++i) {
        auto q=p;
        if (project(b,sequence[i].action,q)) {
            slots.push_back(i);
            options.push_back({sequence[i],priority(q)});
        }
    }
    std::stable_sort(options.begin(),options.end(),[](const Option &x,const Option &y) {
        return x.rank>y.rank;
    });
    for (std::size_t j=0;j<slots.size();++j) sequence[slots[j]]=options[j].move;
}
} // namespace dupre::lesson
