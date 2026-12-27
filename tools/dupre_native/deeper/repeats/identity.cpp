#include "observe.hpp"

using namespace dupre;
using namespace dupre::repeat;

int main() {
    Board a{};
    a.count=1;
    a.pieces[0].id=a.cells[0]=1;
    a.pieces[0].hp=1;
    a.pieces[0].grant_count=2;
    a.pieces[0].grants={Type::knight,Type::rook};
    a.pursuit.count=a.mortar_count=1;
    a.stored[0].piece=a.pieces[0];
    assert(same_except_history(a,a));
    int n=0;
    auto different = [&](auto modify) {
        Board b=a;
        modify(b);
        assert(!same_except_history(a,b) && !same_except_history(b,a));
        ++n;
    };
    different([](Board &b){ b.actor=Side::black; });
    different([](Board &b){ b.turn++; });
    different([](Board &b){ b.streams[1]++; });
    different([](Board &b){ b.result=Result::draw; });
    different([](Board &b){ b.next_id++; });
    different([](Board &b){ b.sequence++; });
    different([](Board &b){ b.cooldowns_disabled=true; });
    different([](Board &b){ b.choice.kind=Prompt::split; });
    different([](Board &b){ b.queued++; });
    different([](Board &b){ b.passes++; });
    different([](Board &b){ b.pieces[0].id++; });
    different([](Board &b){ b.pieces[0].at++; });
    different([](Board &b){ b.pieces[0].hp++; });
    different([](Board &b){ b.pieces[0].stunned=true; });
    different([](Board &b){ b.pieces[0].cooldown++; });
    different([](Board &b){ b.pieces[0].moved=true; });
    different([](Board &b){ b.pieces[0].grants={Type::rook,Type::knight}; });
    different([](Board &b){ b.pieces[0].grant_count=1; });
    different([](Board &b){ b.mortars[0].landing++; });
    different([](Board &b){ b.mortars[0].anchor++; });
    different([](Board &b){ b.pursuit.marks[0]++; });
    different([](Board &b){ b.pursuit.black_marks++; });
    different([](Board &b){ b.pursuit.shots[0].due++; });
    different([](Board &b){ b.pursuit.shots[0].mortars_before++; });
    different([](Board &b){ b.pursuit.shots[0].target++; });
    different([](Board &b){ b.stored[0].turns++; });
    different([](Board &b){ b.stored[0].piece.type=Type::slime_pawn; });
    auto state=a;
    state.last.from=0;
    state.last.to=16;
    assert(two_rows(state.last) && !strict(a.last,state.last));
    state.last.to=8;
    assert(!two_rows(state.last) && !strict(a.last,state.last));
    Census c;
    Total work=0;
    auto examine=[&](const Board &b,int lo,int hi,int score) {
        Record r(c,b,3,2,lo,hi,work);
        work+=5;
        r.close(score);
    };
    // A position collision alone never counts. Probe lower and upper
    // bounds at the cutoff, then where they no longer suffice.
    examine(a,0,1,10);
    examine(a,5,10,10);
    examine(a,5,11,10);
    assert(c.direct.matches==2 && c.direct.usable==1 && c.direct.work==5);
    examine(a,11,12,10);
    examine(a,10,12,10);
    examine(a,9,12,10);
    assert(c.direct.usable==3);
    examine(state,9,12,10);
    assert(c.direct.usable==3 && c.relaxed.usable==4);
    state.last.to=16;
    examine(state,9,12,10);
    assert(c.relaxed.usable==4);
    // Same branch, distinct saved descendant. Charge it to the outer hit once.
    {
        Record parent(c,state,3,2,0,1,work);
        work+=3;
        examine(state,9,12,10);
        work+=2;
        parent.close(10);
    }
    assert(c.direct.work==25 && c.direct.usable==5 && c.direct.credited==4);
    assert(c.relaxed.work==30 && c.relaxed.usable==6 && c.relaxed.credited==5);
    std::cout << n << '\n';
}
