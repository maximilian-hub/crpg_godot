// Diagnostic build with the deterministic tick source installed.
// Exercise every clock edge of the short search and distributed cuts
// through the longer search, including the first and final polls.
#include <search.hpp>
#include <algorithm>
#include <cassert>
#include <iostream>

namespace {
using namespace dupre;
constexpr int never = 100000000;
int deadlines, partial, previous, unscored, probed, retained, work_limits;

Search ask(const Board &b,int depth,int deadline=never,int interrupt=-1,int work=-1) {
    Limits l;
    l.retained_wins = l.offline_wraith = true;
    l.depth = depth;
    l.cancel = &Clock::cancelled;
    Clock::tick = -1;
    Clock::interrupt = interrupt;
    Clock::cancelled = false;
    l.deadline = Clock::at(deadline);
    l.work = work;
    return search(b,IdSupply{5,5,8,0},l);
}

void same(const Line &a,const Line &b) {
    assert(a.moves == b.moves && a.score == b.score && a.count == b.count && a.ending == b.ending);
}
void prefix(const Board &b,const Search &ref,const Search &r,Stop expected) {
    assert(r.stop == expected || (expected==Stop::clock && r.stop==Stop::none));
    assert(r.iterations.size() <= ref.iterations.size());
    assert(r.entries <= ref.entries && r.entries <= r.counts.leaves);
    assert(r.selected.count && legal(b,r.selected.moves[0].action));
    assert(r.solution.empty() && r.verification == Verification::none);
    for (std::size_t i=0;i<r.iterations.size();++i) {
        same(r.iterations[i].line,ref.iterations[i].line);
        assert(r.iterations[i].counts.resolutions == ref.iterations[i].counts.resolutions);
    }
    if (r.entries) ++probed;
    if (r.scored) {
        assert(!r.iterations.empty() && !r.pair);
        same(r.selected,r.iterations.back().line);
        if (r.stop!=Stop::none) ++previous;
        if (r.selected.ending!=-128) ++retained;
    } else {
        ++unscored;
        assert(r.selected.ending==-128 && r.selected.count==1);
        if (r.pair) {
            ++partial;
            assert(r.status==Selection::partial);
            assert(r.selected.moves[0]==r.pair->alternative.plan);
            assert(r.pair->alternative.bound==Bound::exact && r.pair->prior.bound==Bound::exact);
            assert(r.pair->alternative.score>r.pair->prior.score);
        } else assert(r.status==Selection::fallback || r.status==Selection::refuted);
    }
}

void exercise(const Board &b,int depth) {
    const auto ref=ask(b,depth);
    const int end=Clock::tick;
    assert(ref.stop==Stop::none && ref.entries && int(ref.iterations.size())==depth);
    assert(end > 2 && end < never);
    const int stride=depth==2 ? 1 : std::max(1,end/48);
    for (int t=0;;t=std::min(t+stride,end)) {
        const auto r=ask(b,depth,t);
        prefix(b,ref,r,Stop::clock);
        const auto dropped=ask(b,depth,never,t);
        assert(dropped.stop==Stop::cancelled && dropped.entries==0 && !dropped.scored);
        assert(dropped.iterations.empty() && !dropped.selected.count && dropped.selected.ending==-128);
        assert(!dropped.pair && dropped.tables.empty());
        ++deadlines;
        if (t==end) break;
    }
    same(ref.selected,ask(b,depth,end+1,end+1).selected);
    const int count=ref.counts.resolutions;
    const int step=depth==2 ? 1 : std::max(1,count/80);
    for (int i=0;;i=std::min(count,i+step)) {
        const auto r=ask(b,depth,never,-1,i);
        prefix(b,ref,r,i==count ? Stop::none : Stop::work);
        assert(r.counts.resolutions==i);
        ++work_limits;
        if (i==count) break;
    }
}
void contact(Side side,int a,int d,Type own,int x,Type other,int y) {
    Board b{};
    b.actor=side;
    b.next_id=5;
    b.turn=1;
    const auto enemy=side==Side::white ? Side::black : Side::white;
    const auto put=[&](Side color,Type type,int sq) {
        Piece &p=b.pieces[b.count];
        p.id=++b.count;
        p.at=sq^(side==Side::white ? 0 : 56);
        p.side=color;
        p.type=type;
        p.max_hp=p.hp=p.power=1;
        p.moved=true;
        b.cells[p.at]=b.count;
    };
    put(side,Type::classic,a);
    put(enemy,Type::classic,d);
    put(side,own,x);
    put(enemy,other,y);
    exercise(b,2);
    exercise(b,4);
}
}

int main() {
    for (Side s : {Side::white,Side::black}) {
        contact(s,35,48,Type::bishop,43,Type::pawn,28);
        contact(s,63,46,Type::rook,56,Type::queen,62);
        contact(s,61,7,Type::pawn,10,Type::queen,1);
        contact(s,35,55,Type::pawn,52,Type::pawn,28);
    }
    std::cout << deadlines << ' ' << work_limits << ' ' << partial << ' ' << previous << ' '
              << unscored << ' ' << probed << ' ' << retained << std::endl;
}
