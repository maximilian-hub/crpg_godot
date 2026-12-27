// Test-only translation unit. Exercise the real stop and handoff paths
// with a clock that can expire on any read inside the proof.
#include "search.cpp"
#include "search_json.hpp"
#include <cassert>
#include <iostream>
#include <iterator>
#include <thread>

using namespace dupre;

namespace {
int tested = 0, checks = 0, cancels = 0, cuts = 0, attempts = 0, refuted = 0;

Search run(const Board &b, IdSupply ids, Total tick=-1, bool cancel=false, int work=-1) {
    Clock::tick = -1;
    Clock::interrupt = cancel ? tick : -1;
    Clock::cancelled = false;
    Limits lim;
    lim.work = work;
    lim.depth = 7;
    lim.retained_wins = lim.offline_wraith = true;
    lim.cancel = &Clock::cancelled;
    lim.deadline = Clock::at(!cancel && tick>=0 ? tick : 1000000000);
    return search(b,ids,lim);
}

void retained(const Search &full, const Search &r, Stop cause) {
    assert(cause==r.stop && r.status==Selection::last && r.scored && !r.estimate && !r.pair);
    assert(r.verification==Verification::none && r.strategy.empty() && r.proof.empty());
    assert(r.selected.moves==full.selected.moves && r.selected.score==full.selected.score);
    const auto n = full.iterations.size();
    assert(r.iterations.size()==n && r.tables.size()==n);
    for (size_t i=0;i<n;++i) {
        const auto &a = full.iterations[i], &b = r.iterations[i];
        assert(a.line.moves==b.line.moves && a.line.score==b.line.score && a.elapsed_us==b.elapsed_us);
        assert(a.counts.resolutions==b.counts.resolutions && full.tables[i].size()==r.tables[i].size());
        for (size_t j=0;j<r.tables[i].size();++j) {
            const auto &x = full.tables[i][j], &y = r.tables[i][j];
            assert(x.bound==y.bound && x.score==y.score && x.plan==y.plan);
        }
    }
}

bool attempt(const Board &b, IdSupply ids, Line line, int depth, Total work, Bound bound=Bound::exact,
             bool veto=false, bool diagnostic=false, bool spent=false) {
    Limits lim;
    lim.depth = 7;
    lim.retained_wins = lim.offline_wraith = true;
    lim.exact_roots = diagnostic;
    Engine e{b,ids,lim};
    if (veto) e.out.vetoes.push_back({line.moves[0],line.moves[1]});
    e.out.tables.push_back({{line.moves[0],line.score,bound}});
    e.out.strategy_work = spent ? std::clamp<Total>(work/4,64,65536) : 0;
    e.out.counts.resolutions = work+e.out.strategy_work;
    ++attempts;
    const bool ok = e.verify_strategy(line,depth);
    assert((e.out.verification==Verification::strategy_win)==ok && e.out.strategy.empty()!=ok);
    assert(e.out.counts.resolutions==work+e.out.strategy_work);
    if (spent) assert(e.out.strategy_work==std::clamp<Total>(work/4,64,65536));
    return ok;
}

void test(const cJSON *input) {
    auto s = wire::decode(wire::field(input,"position"),false);
    const auto ids = wire::reserve_ids(s,64);
    const auto &b = s.board;
    const auto full = run(b,ids);
    const auto last = Clock::tick;
    const int d = int(full.iterations.size());
    const auto &line = full.selected;
    assert(full.stop==Stop::none && full.status==Selection::completed && d>=3);
    assert(full.verification==Verification::strategy_win && !full.strategy.empty() && !full.estimate);
    const auto mark = full.iterations.back().elapsed_us/1000;
    const auto used = full.iterations.back().counts.resolutions;
    const auto ordinary = full.counts.resolutions-full.strategy_work;
    assert(last>mark && ordinary-used==full.replay_work);
    assert(attempt(b,ids,line,d,ordinary));
    assert(!attempt(b,ids,line,d,ordinary,Bound::upper));
    assert(!attempt(b,ids,line,d,ordinary,Bound::lower));
    assert(!attempt(b,ids,line,d,ordinary,Bound::exact,true));
    assert(!attempt(b,ids,line,d,ordinary,Bound::exact,false,true));
    assert(!attempt(b,ids,line,d,ordinary,Bound::exact,false,false,true));
    assert(!attempt(b,ids,line,2,ordinary) && !attempt(b,ids,line,7,ordinary));
    Line broken = line;
    --broken.score;
    assert(!attempt(b,ids,broken,d,ordinary));
    broken = line;
    broken.moves[0].promotion = Type::queen;
    assert(!attempt(b,ids,broken,d,ordinary));
    broken = line;
    broken.moves[0].action.id = 0;
    assert(!attempt(b,ids,broken,d,ordinary));

    if (auto fake=cJSON_GetObjectItemCaseSensitive(input,"speculative")) {
        // The advertised three-ply win against a chosen defense is legal.
        // The knight can instead stop it. Winning in five is different.
        Line tempting{victory-3};
        tempting.count = 3;
        auto state = b;
        for (int i=0;i<3;++i) {
            const auto cmd = wire::command(s,cJSON_GetArrayItem(fake,i));
            const auto next = resolve(state,cmd,ids);
            assert(next.status==Status::completed);
            tempting.moves[i] = {cmd.action,{}};
            state = next.state;
        }
        assert(won(state.result,b.actor) && line.count==5);
        assert(!attempt(b,ids,tempting,3,1000000));
        ++refuted;
    }
    for (Total i=mark;i<=last;++i) {
        auto z = run(b,ids,i,true);
        assert(z.stop==Stop::cancelled && !z.scored && !z.selected.count && !z.counts.resolutions);
        assert(z.strategy.empty() && !z.strategy_work && z.proof.empty() && !z.replay_work);
        assert(z.iterations.empty() && z.tables.empty() && z.verification==Verification::none);
        ++cancels;
        if (i==mark) continue;
        retained(full,run(b,ids,i),Stop::clock);
        ++checks;
    }
    for (int i=int(used);i<full.counts.resolutions;++i) {
        auto z = run(b,ids,-1,false,i);
        retained(full,z,Stop::work);
        assert(z.counts.resolutions==i && z.replay_work+z.strategy_work==i-used);
        ++cuts;
    }
    const auto just = run(b,ids,last+1,false,int(full.counts.resolutions));
    assert(just.stop==Stop::none && just.verification==Verification::strategy_win && just.strategy==full.strategy);
    ++tested;
}
} // namespace

int main() {
    auto rows = wire::parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    std::thread worker([&] {
        const cJSON *item = nullptr;
        cJSON_ArrayForEach(item,rows.get()) test(item);
    });
    worker.join();
    std::cout << "{\"positions\":" << tested << ",\"adversarial\":" << attempts << ",\"false_lines\":" << refuted
              << ",\"clock\":" << checks << ",\"cancel\":" << cancels << ",\"work\":" << cuts << "}\n";
}
