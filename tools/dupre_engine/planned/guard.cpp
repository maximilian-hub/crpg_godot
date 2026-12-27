// Adversarial proof and interruption tests. No change to production clock code.
#include "search.cpp"
#include "search_json.hpp"
#include <cassert>
#include <iostream>
#include <iterator>
#include <thread>

using namespace dupre;

namespace {
int work = 0, clocks = 0, cancels = 0, rejected = 0;

Side other_side(Side s) { return s == Side::white ? Side::black : Side::white; }

Search trial(const Board &b, IdSupply ids, int budget = -1, int tick = -1, bool cancel = false) {
    Limits limits;
    limits.offline_wraith = limits.retained_wins = true;
    limits.depth = 7;
    limits.work = budget;
    limits.cancel = &Clock::cancelled;
    Clock::tick = -1;
    Clock::interrupt = cancel ? tick : -1;
    Clock::cancelled = false;
    limits.deadline = Clock::at(!cancel && tick >= 0 ? tick : 1000000000);
    return search(b,ids,limits);
}

void stopped(const Search &r, const Search &full, Stop why) {
    assert(r.stop == why && r.verification == Verification::none && r.strategy.empty());
    assert(r.status == Selection::last && r.scored && r.iterations.size() == 2);
    assert(r.selected.count == 2 && r.selected.moves == full.selected.moves);
    assert(r.selected.score == full.selected.score && r.tables.size() == 2);
}

void mutation_tests(const Board &original, IdSupply ids, const Line &line) {
    Board root = original;
    Limits limits;
    limits.offline_wraith = limits.retained_wins = true;
    limits.depth = 7;
    Engine e{root,ids,limits};
    generate(root,e.legal);
    const Plan &first = line.moves[0];
    Step prompt = e.apply(root,Command{first.action});
    assert(prompt.status == Status::pending && Engine::choice_index(prompt.state,first));
    auto deny = [&](Board state, Plan p) {
        assert(!Engine::choice_index(state,p));
        ++rejected;
    };
    const Board &ready = prompt.state;
    Board t = ready;
    t.choice.owner = other_side(root.actor);
    deny(t,first);
    t = ready;
    t.choice.actor = other_side(root.actor);
    deny(t,first);
    t = ready;
    t.choice.released = true;
    deny(t,first);
    t = ready;
    t.choice.caller = 0;
    deny(t,first);
    t = ready;
    t.choice.phase = Phase::entry;
    deny(t,first);
    t = ready;
    t.choice.kind = Prompt::release;
    deny(t,first);
    if (first.grant) {
        t = ready;
        t.choice.recipient = 0;
        deny(t,first);
        t.choice.recipient = first.action.id;
        deny(t,first);
    }
    Plan p = first;
    p.action.to = p.action.from;
    deny(ready,p);
    p = first;
    p.promotion = p.grant = Type::knight;
    deny(ready,p);
    deny(ready,Plan{first.action,{}});
    p = first;
    (first.grant ? p.grant : p.promotion) = Type::classic;
    deny(ready,p);

    // Even if a corrupted table and line agree, the verifier should
    // resolve the commands itself. The same actor must move twice.
    auto invalid = [&](const Line &bad, Bound bound = Bound::exact) {
        e.out.tables = {{{bad.moves[0],bad.score,bound}}};
        assert(!e.verify_line(bad,2));
        assert(e.out.strategy.empty() && e.out.verification == Verification::none);
        ++rejected;
    };
    invalid(line,Bound::upper);
    invalid(line,Bound::lower);
    e.out.vetoes.push_back({first,line.moves[1]});
    invalid(line);
    e.out.vetoes.clear();
    Line bad = line;
    bad.moves[1].action.side = other_side(root.actor);
    invalid(bad);
    bad = line;
    bad.moves[1].action.to = bad.moves[1].action.from;
    invalid(bad);
    bad = line;
    bad.moves[1].grant = Type::rook;
    invalid(bad);
    bad = line;
    bad.moves[0].action.id = 0;
    invalid(bad);
    bad = line;
    bad.count = 3;
    invalid(bad);
    bad = line;
    bad.score = victory-1;
    invalid(bad);
    bad = line;
    (first.grant ? bad.moves[0].grant : bad.moves[0].promotion) = Type::bishop;
    invalid(bad);
    for (auto &piece : root.pieces) {
        if (!piece.id || piece.side == root.actor || !king(piece.type)) continue;
        piece.stunned = false;
        piece.stun_timer = 0;
    }
    invalid(line);
    root = original;
    for (auto &piece : root.pieces) {
        if (piece.id && piece.side != root.actor && king(piece.type))
            piece.hp = piece.max_hp = 99;
    }
    invalid(line);
    root = original;
    e.out = {};
    e.out.tables = {{{first,line.score,Bound::exact}}};
    assert(e.verify_line(line,2) && e.out.strategy.size() == 3 && e.out.strategy_work == 3);
}

void run(wire::Snapshot s) {
    const auto ids = wire::reserve_ids(s,8*(max_depth+1));
    const Search full = trial(s.board,ids);
    const auto last = Clock::tick, start = full.iterations.back().elapsed_us / 1000;
    assert(full.stop == Stop::none && full.iterations.size() == 2 && full.strategy.size() == 3);
    assert(full.verification == Verification::strategy_win && full.strategy_work == 3);
    assert(full.counts.resolutions == full.iterations.back().counts.resolutions+3);
    assert(last > start);
    for (int t = int(start+1); t <= last; ++t) {
        const auto paused = trial(s.board,ids,-1,t);
        stopped(paused,full,Stop::clock);
        ++clocks;
        const auto discarded = trial(s.board,ids,-1,t,true);
        assert(discarded.stop == Stop::cancelled && discarded.verification == Verification::none);
        assert(discarded.iterations.empty() && discarded.tables.empty() && !discarded.selected.count);
        assert(discarded.strategy.empty() && !discarded.scored);
        ++cancels;
    }
    for (int i=0; i<3; ++i) {
        const int n = int(full.counts.resolutions)-3+i;
        const auto limited = trial(s.board,ids,n);
        stopped(limited,full,Stop::work);
        assert(limited.counts.resolutions == n && limited.strategy_work == i);
        ++work;
    }
    mutation_tests(s.board,ids,full.selected);
}
} // namespace

int main() {
    const auto inputs = wire::parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    std::thread worker([&] {
        const cJSON *item = nullptr;
        cJSON_ArrayForEach(item,inputs.get()) run(wire::decode(item,false));
    });
    worker.join();
    std::cout << "{\"work\":" << work << ",\"deadlines\":" << clocks << ",\"cancel\":" << cancels
              << ",\"mutations\":" << rejected << "}\n";
}
