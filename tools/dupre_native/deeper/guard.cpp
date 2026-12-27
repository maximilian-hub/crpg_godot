// Offline tests only. Use the real resolver and search on a worker stack.
#include "resolve.cpp"
#include "search.cpp"
#include "search_json.hpp"
#include <cassert>
#include <iostream>
#include <iterator>
#include <thread>

using namespace dupre;

namespace {
int deadlines = 0, cancellations = 0, stops = 0, comparisons = 0, late = 0;

void storage(wire::Snapshot &s) {
    static_assert(max_depth == 7);
    Line line;
    for (int i = 1; i <= max_depth+1; ++i) {
        Plan p{};
        p.action.id = i;
        line.prepend(p);
    }
    try { line.prepend({}); assert(false); }
    catch (Stop stop) { assert(stop == Stop::unsupported); }
    for (int i = 0; i <= max_depth; ++i) assert(line.moves[i].action.id == max_depth+1-i);

    const auto ids = wire::reserve_ids(s,8*(max_depth+1));
    assert(ids.pairs == 64 && ids.effects);
    int j = 0;
    for (auto kind : {Resolver::Identity::piece,Resolver::Identity::entity,Resolver::Identity::effect}) {
        Board b = s.board;
        const char *prefix = j == 0 ? "piece_" : j == 1 ? "entity_" : "effect_";
        Resolver resolver{b,ids,nullptr};
        for (Id i = 0; i < ids.pairs; ++i) {
            const auto name = prefix+std::to_string(b.next_id);
            assert(s.names.at(resolver.allocate(kind)) == name);
        }
        const auto before = b.next_id;
        try { resolver.allocate(kind); assert(false); }
        catch (Unsupported) { assert(b.next_id == before); }
        ++j;
    }
    for (int ply = 1; ply <= max_depth+1; ++ply) {
        Board b = s.board;
        b.result = Result::white;
        assert(evaluate(b,Side::white,ply) == victory-ply);
        assert(evaluate(b,Side::black,ply) == ply-victory);
        b.result = Result::draw;
        assert(evaluate(b,Side::black,ply) == 0);
    }
}

Search trial(const Board &b, IdSupply ids, int work, std::int64_t tick, bool cancel) {
    Limits limits;
    limits.offline_wraith = limits.retained_wins = true;
    limits.depth = 7;
    limits.work = work;
    limits.cancel = &Clock::cancelled;
    Clock::tick = -1;
    Clock::interrupt = cancel ? tick : -1;
    Clock::cancelled = false;
    limits.deadline = Clock::at(!cancel && tick >= 0 ? tick : 1000000000);
    return search(b,ids,limits);
}

void validate(const Search &s, const Search &full, int depth, Stop stop) {
    assert(s.stop == stop && int(s.iterations.size()) == depth && s.selected.count);
    for (int i=0; i<depth; ++i) {
        const auto &p = s.iterations[i], &q = full.iterations[i];
        assert(p.line.count == q.line.count && p.line.moves == q.line.moves && p.line.score == q.line.score);
        assert(p.counts.resolutions == q.counts.resolutions);
        assert(s.tables[i].size() == full.tables[i].size());
        for (size_t j=0; j<s.tables[i].size(); ++j) {
            const Row &a = s.tables[i][j], &b = full.tables[i][j];
            assert(a.bound == b.bound && a.score == b.score && a.plan == b.plan);
        }
    }
    const auto &settled = s.iterations.back().line;
    if (s.status == Selection::partial) {
        const auto &p = s.pair.value();
        assert(!s.scored && s.selected.count == 1 && p.depth == depth+1);
        assert(p.prior.bound == Bound::exact && p.alternative.bound == Bound::exact);
        assert(p.prior.plan == settled.moves[0] && p.alternative.plan == s.selected.moves[0]);
        assert(p.alternative.score > p.prior.score);
        ++comparisons;
    } else {
        assert(s.status == Selection::last && !s.pair && s.scored);
        assert(settled.count == s.selected.count && settled.moves == s.selected.moves);
        assert(settled.score == s.selected.score);
    }
}

void boundaries(wire::Snapshot s) {
    const auto ids = wire::reserve_ids(s,8*(max_depth+1));
    const Search full = trial(s.board,ids,-1,-1,false);
    assert(full.stop == Stop::none && full.iterations.size() == 7);
    for (int depth : {5,6}) {
        const auto &a = full.iterations[depth-1], &b = full.iterations[depth];
        const auto lo = a.elapsed_us/1000, hi = b.elapsed_us/1000;
        assert(hi > lo+5 && b.counts.resolutions > a.counts.resolutions+2);
        for (auto tick : {lo-1,lo+1,lo+3,(lo+hi)/2,hi-1}) {
            auto result = trial(s.board,ids,-1,tick,false);
            validate(result,full,depth-(tick < lo),Stop::clock);
            ++deadlines;
            auto dropped = trial(s.board,ids,-1,tick,true);
            // At the very last poll the clock is read just after the
            // cancellation check. Diagnose that interval separately.
            if (dropped.stop == Stop::none) {
                assert(depth == 6 && tick == hi-1 && dropped.iterations.size() == 7 && Clock::cancelled);
                ++late;
                continue;
            }
            assert(dropped.stop == Stop::cancelled && !dropped.selected.count && !dropped.scored);
            assert(dropped.iterations.empty() && dropped.tables.empty() && !dropped.pair);
            ++cancellations;
        }
        const int start = a.counts.resolutions, end = b.counts.resolutions;
        for (int work : {start-1,start,start+1,(start+end)/2,end-1}) {
            const auto result = trial(s.board,ids,work,-1,false);
            validate(result,full,depth-(work < start),Stop::work);
            assert(result.counts.resolutions == work);
            ++stops;
        }
    }
}
} // namespace

int main() {
    const auto input = wire::parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    std::thread worker([&] {
        const cJSON *item = nullptr;
        int i = 0;
        cJSON_ArrayForEach(item,input.get()) {
            auto s = wire::decode(item,false);
            boundaries(s);
            if (!i++) storage(s);
        }
    });
    worker.join();
    std::cout << "{\"deadlines\":" << deadlines << ",\"cancel\":" << cancellations
              << ",\"work\":" << stops << ",\"partial\":" << comparisons << ",\"late\":" << late << "}\n";
}
