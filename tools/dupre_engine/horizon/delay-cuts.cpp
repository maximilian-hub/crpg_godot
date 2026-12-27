// Check every possible deadline, cancellation and work cut in both colors.
#include <search.hpp>
#include <cassert>
#include <iostream>

namespace {
using namespace dupre;
constexpr int never = 1000000;
int ticks, budgets, during, last;

Search ask(const Board &b, int deadline=never, int cancel=-1, int work=-1,
           int depth=20, bool exact=false, bool allow=true) {
    Limits limits;
    Clock::tick=-1;
    Clock::interrupt=cancel;
    Clock::cancelled=false;
    limits.deadline=Clock::at(deadline);
    limits.cancel=&Clock::cancelled;
    limits.depth=depth;
    limits.work=work;
    limits.retained_wins=allow;
    limits.exact_roots=exact;
    return search(b,IdSupply{4,4,40,0},limits);
}

void complete(const Search &s) {
    assert(s.verification==Verification::longest_defense && s.scored);
    assert(s.stop==Stop::none && s.status==Selection::completed);
    assert(s.selected.score==2-victory && s.selected.count==2);
    assert(s.defense_work>0 && s.strategy.empty() && s.proof.empty());
    assert(s.force.size()==4 && s.force.front()==-3 && s.delay.size()==1);
}

void check(const Board &b,const Search &ref,const Search &r,Stop expected) {
    assert(r.stop==expected && r.iterations.size()<=ref.iterations.size());
    assert(r.defense_work<=ref.defense_work && r.counts.resolutions<=ref.counts.resolutions);
    assert(r.force.empty() && r.delay.empty() && r.verification==Verification::none);
    assert(r.selected.count && legal(b,r.selected.moves[0].action));
    for (std::size_t i=0;i<r.iterations.size();++i) {
        const auto &x=r.iterations[i], &y=ref.iterations[i];
        assert(x.line.score==y.line.score && x.line.count==y.line.count && x.line.moves==y.line.moves);
        assert(x.counts.resolutions==y.counts.resolutions);
    }
    if (r.defense_work) {
        assert(r.scored && r.selected.moves==ref.selected.moves && r.selected.score==ref.selected.score);
        ++during;
        if (r.defense_work==ref.defense_work) ++last;
    }
}

void exercise(Side side) {
    Board b;
    b.actor=side;
    b.turn=1;
    b.next_id=4;
    const auto enemy=side==Side::white ? Side::black : Side::white;
    auto put=[&](Type type, Side color,int at) {
        auto &p=b.pieces[b.count];
        p.id=++b.count;
        p.at=at^(side==Side::black ? 0 : 56);
        p.side=color;
        p.type=type;
        p.moved=true;
        p.hp=p.power=p.max_hp=1;
        b.cells[p.at]=b.count;
    };
    // Ka8 against Kc6 Qb6. All three legal king moves lose to one reply.
    put(Type::classic,side,0);
    put(Type::classic,enemy,18);
    put(Type::queen,enemy,17);
    const Search ref=ask(b);
    const int end=Clock::tick;
    complete(ref);
    assert(end<never && end>0);
    for (int i=0; i<=end; ++i) {
        auto t=ask(b,i);
        check(b,ref,t,Stop::clock);
        const auto c=ask(b,never,i);
        assert(c.stop==Stop::cancelled && c.verification==Verification::none && !c.scored);
        assert(c.force.empty() && c.delay.empty() && c.iterations.empty() && !c.defense_work);
        assert(c.tables.empty() && !c.selected.count);
        ++ticks;
    }
    complete(ask(b,end+1,end+1));
    for (int w=0; w<ref.counts.resolutions; ++w) {
        const auto t=ask(b,never,-1,w);
        check(b,ref,t,Stop::work);
        assert(t.counts.resolutions==w);
        ++budgets;
    }
    complete(ask(b,never,-1,ref.counts.resolutions));
    for (const auto &s : {ask(b,never,-1,-1,2), ask(b,never,-1,-1,3,true),
                           ask(b,never,-1,-1,3,false,false)}) {
        assert(s.verification==Verification::none && !s.defense_work && s.scored);
        assert(s.force.empty() && s.delay.empty() && s.selected.score==2-victory);
    }
}
} // namespace

int main() {
    exercise(dupre::Side::white);
    exercise(dupre::Side::black);
    assert(during>0 && last>0);
    std::cout << ticks << " " << budgets << " " << during << " " << last << '\n';
}
