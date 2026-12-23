// Diagnostic translation unit only. Exercise the private verifier with
// invalid claims that a correct completed search would never publish.
#include "search.cpp"
#include "search_json.hpp"
#include <cassert>
#include <iostream>
#include <iterator>

using namespace dupre;

void check(Board b, IdSupply ids) {
    Limits limits;
    limits.offline_wraith = limits.retained_wins = true;
    limits.depth = 5;
    // Clock polls are skipped entirely when there is no deadline.
    limits.deadline = Clock::now()+std::chrono::hours(1);
    const auto proof = search(b,ids,limits);
    assert(proof.verification == Verification::retained_win && proof.iterations.size() == 2);
    const Line line = proof.selected;
    assert(line.count == 2 && proof.replay_work == 2);
    const Row exact{line.moves[0],line.score,Bound::exact};
    auto probe = [&](const Board &board, Line claim, Row row) {
        Engine e{board,ids,limits};
        e.out.tables.push_back({row});
        assert(!e.verify_retained(claim,2) && e.out.verification == Verification::none);
        return e.out.replay_work;
    };
    for (Bound bound : {Bound::upper,Bound::lower}) {
        auto row = exact;
        row.bound = bound;
        assert(probe(b,line,row)==0);
    }
    auto row = exact;
    --row.score;
    assert(probe(b,line,row)==0);
    auto bad = line;
    --bad.score;
    assert(probe(b,bad,row)==0);
    bad = line;
    bad.moves[1].promotion = Type::queen;
    assert(probe(b,bad,exact)==1);
    bad.moves[1] = {};
    assert(probe(b,bad,exact)==1);

    // Same first command, but the king survives the second hit, dies
    // prematurely or gets a real decision between the two attacks.
    for (int hp : {3,1,2}) {
        auto altered = b;
        for (int i=0; i<b.count; ++i) {
            auto &p = altered.pieces[i];
            if (p.type != Type::wraith) continue;
            p.hp = hp;
            if (hp == 2) p.stun_timer = 1;
        }
        const auto step = resolve(altered,Command{exact.plan.action},ids);
        if (hp==2) assert(step.state.actor!=b.actor && step.state.result==Result::ongoing);
        assert(probe(altered,line,exact)==(hp==3 ? 2 : 1));
    }

    // Force the existing transition guard to see an unexpected stream.
    Engine e{b,ids,limits};
    auto changed = b;
    changed.streams[0] ^= 1;
    try {
        e.apply(changed,Command{exact.plan.action});
        assert(false);
    } catch (Stop stop) { assert(stop==Stop::unsupported); }

    // Trip cancellation on the first replayed command, before the next poll.
    std::atomic<bool> cancel{false};
    e.limits.cancel = e.limits.searched = &cancel;
    e.out = {};
    e.out.tables.push_back({exact});
    try {
        e.verify_retained(line,2);
        assert(false);
    } catch (Stop stop) {
        assert(stop==Stop::cancelled && e.out.verification==Verification::none && e.out.replay_work==1);
    }
    const auto discarded = search(b,ids,e.limits);
    assert(discarded.stop==Stop::cancelled && !discarded.scored && !discarded.selected.count);

    // The test clock advances one millisecond per read. Sweep every poll
    // from publication through the final post-terminal check and one beyond.
    const auto elapsed = std::chrono::microseconds(proof.iterations.back().elapsed_us);
    for (int tick=1; tick<=8; ++tick) {
        limits.deadline = Clock::now()+elapsed+std::chrono::milliseconds(1+tick);
        const Search r = search(b,ids,limits);
        assert(r.iterations.size()==2 && r.tables.size()==2 && r.scored);
        assert(r.selected.score==line.score && r.selected.moves==line.moves);
        if (tick==8) {
            assert(r.stop==Stop::none && r.verification==Verification::retained_win);
        } else {
            assert(r.stop==Stop::clock && r.status==Selection::last && r.verification==Verification::none);
            assert(r.replay_work==(tick<=2 ? 0 : tick<=5 ? 1 : 2));
        }
    }
}

int main() {
    const auto input = wire::parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    assert(cJSON_GetArraySize(input.get())==2);
    const cJSON *item = nullptr;
    cJSON_ArrayForEach(item,input.get()) {
        auto s = wire::decode(item,false);
        const auto ids = wire::reserve_ids(s,8*(max_depth+1));
        check(s.board,ids);
    }
    std::cout << "Verified two colors, invalid claims, actor changes, streams, cancellation and 16 deadlines\n";
}
