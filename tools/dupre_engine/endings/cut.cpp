// Diagnostic clock, never linked into a player.
#include <search.hpp>
#include <classic.hpp>
#include <cassert>
#include <iostream>

namespace {
using namespace dupre;

Search ask(const Board &b, int deadline, int cancellation) {
    Limits limits;
    limits.offline_wraith = limits.retained_wins = true;
    limits.depth = 7;
    limits.cancel = &Clock::cancelled;
    Clock::tick = -1;
    Clock::interrupt = cancellation;
    Clock::cancelled = false;
    limits.deadline = Clock::at(deadline);
    return search(b,IdSupply{4,4,1,0},limits);
}

void add(Board &b, Side side, Type type, Square sq) {
    auto &p = b.pieces[b.count];
    p.id = ++b.count;
    p.type = type;
    p.at = sq;
    p.side = side;
    p.max_hp = p.hp = p.power = 1;
    p.moved = true;
    b.cells[sq] = b.count;
}

void reject(Board b) {
    assert(ending::index(b) == ending::count);
}

void exclusions(const Board &legal) {
    Board b = legal;
    b.queued = 1; reject(b);
    b = legal; b.pursuit.count = 1; reject(b);
    b = legal; b.mortar_count = 1; reject(b);
    b = legal; b.choice.kind = Prompt::promotion; reject(b);
    b = legal; b.stored[0].piece.id = 5; reject(b);
    b = legal; b.stored[1].piece.id = 5; reject(b);
    b = legal; b.pieces[1].scheduled = 1; reject(b);
    b = legal; b.pieces[1].initial_pending = true; reject(b);
    b = legal; b.pieces[1].reset_pending = true; reject(b);
    b = legal; b.pieces[1].stun_timer = 2; reject(b);
    b = legal; b.pieces[1].power = 2; reject(b);
    b = legal; b.pieces[1].hp = 0; reject(b);
    b = legal; b.pieces[1].grant_count = 1; reject(b);
    b = legal; b.pieces[1].side = b.pieces[0].side; reject(b);
    b = legal; b.pieces[2].type = Type::bone; reject(b);
    b = legal; b.pieces[2].type = Type::slime_pawn; reject(b);
    b = legal; b.result = Result::draw; reject(b);
}

int exercise(Side side, Type type) {
    Board b{};
    b.turn = 1;
    b.next_id = 4;
    b.actor = side;
    const int m = side == Side::white ? 0 : 56;
    const Side other = side == Side::white ? Side::black : Side::white;
    add(b,side,Type::classic,60^m);
    add(b,other,Type::classic,5^m);
    add(b,side,type,11^m);
    exclusions(b);
    constexpr int none = 999999;
    const auto ref = ask(b,none,-1);
    assert(ref.verification == Verification::tablebase && ref.selected.count == 1 && !ref.solution.empty());
    const int end = Clock::tick;
    assert(end >= int(ref.solution.size()) && end < 64);
    for (int i=0;i<=end;++i) {
        const auto interrupted = ask(b,i,-1);
        assert(interrupted.stop == Stop::clock && !interrupted.scored && interrupted.solution.empty());
        assert(interrupted.status == Selection::fallback && interrupted.verification == Verification::none);
        assert(interrupted.iterations.empty() && interrupted.selected.count == 1);
        assert(legal(b,interrupted.selected.moves[0].action));
        const auto dropped = ask(b,none,i);
        assert(dropped.stop == Stop::cancelled && !dropped.scored && dropped.solution.empty());
        assert(dropped.verification == Verification::none && !dropped.selected.count);
    }
    const auto after = ask(b,end+1,end+1);
    assert(after.stop == Stop::none && after.selected.moves == ref.selected.moves && after.scored);
    return end+1;
}
} // namespace

int main() {
    int n=0;
    for (const Side actor : {Side::white,Side::black})
        for (const Type t : {Type::queen,Type::pawn,Type::rook,Type::bishop,Type::knight})
            n += exercise(actor,t);
    std::cout << n << std::endl;
}
