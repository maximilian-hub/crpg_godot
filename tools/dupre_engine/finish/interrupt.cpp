// Test-only access to the verifier and a synthetic clock. Nothing here is
// linked to the player. The test controls every cancellation and work cut.
#include "search.cpp"
#include "search_json.hpp"
#include <cassert>
#include <iostream>
#include <iterator>
#include <thread>

using namespace dupre;
namespace {
int times = 0, cancels = 0, cuts = 0, cases = 0, adversarial_trials = 0, spoils = 0;

Search probe(const Board &b, IdSupply ids, Total tick=-1, bool cancel=false, int work=-1) {
    Clock::tick = -1;
    Clock::interrupt = cancel ? tick : -1;
    Clock::cancelled = false;
    Limits limits;
    limits.work = work;
    limits.depth = 7;
    limits.cancel = &Clock::cancelled;
    limits.deadline = Clock::at(!cancel && tick>=0 ? tick : 1000000000);
    limits.retained_wins = limits.offline_wraith = true;
    return search(b,ids,limits);
}

void preserved(const Search &full, const Search &r, Stop why) {
    assert(r.stop==why && r.status==Selection::last && r.verification==Verification::none);
    assert(r.proof.empty() && !r.estimate && !r.pair && r.scored);
    assert(r.selected.moves==full.selected.moves && r.selected.score==full.selected.score);
    assert(r.iterations.size()==3 && r.tables.size()==3);
    for (size_t i=0;i<3;++i) {
        const auto &a = full.iterations[i], &b = r.iterations[i];
        assert(a.line.moves==b.line.moves && a.line.score==b.line.score);
        assert(a.counts.resolutions==b.counts.resolutions && full.tables[i].size()==r.tables[i].size());
        for (size_t j=0;j<r.tables[i].size();++j) {
            const auto &x = full.tables[i][j], &y = r.tables[i][j];
            assert(x.bound==y.bound && x.score==y.score && x.plan==y.plan);
        }
    }
}

// Present a convincing but insufficient line. It may be a perfectly legal
// win against one defense while another piece can spoil the entire attack.
void adversary(const Board &b, IdSupply ids, Line line, bool proved) {
    Limits limits;
    limits.depth = 7;
    limits.retained_wins = limits.offline_wraith = true;
    auto attempt = [&](Line l, Bound bound, int depth, bool veto, bool exact) {
        Engine e{b,ids,limits};
        e.limits.exact_roots = exact;
        e.out.tables.push_back({{l.moves[0],l.score,bound}});
        if (veto) e.out.vetoes.push_back({l.moves[0],l.moves[1]});
        const bool ok = e.verify_line(l,depth);
        assert((e.out.verification==Verification::reply_win)==ok && e.out.proof.empty()!=ok);
        ++adversarial_trials;
        return ok;
    };
    assert(attempt(line,Bound::exact,3,false,false)==proved);
    if (!proved) { ++spoils; return; }
    assert(!attempt(line,Bound::upper,3,false,false));
    assert(!attempt(line,Bound::lower,3,false,false));
    assert(!attempt(line,Bound::exact,3,true,false));
    assert(!attempt(line,Bound::exact,2,false,false));
    assert(!attempt(line,Bound::exact,3,false,true));
    for (int p=0;p<3;++p) {
        Line damaged = line;
        damaged.moves[p].promotion = Type::queen;
        assert(!attempt(damaged,Bound::exact,3,false,false));
        damaged = line;
        damaged.moves[p].action.id = 0;
        assert(!attempt(damaged,Bound::exact,3,false,false));
    }
    line.score--;
    assert(!attempt(line,Bound::exact,3,false,false));
}

void test(const cJSON *input) {
    auto s = wire::decode(wire::field(input,"position"),false);
    const auto ids = wire::reserve_ids(s,64);
    const auto &b = s.board;
    if (auto fake=cJSON_GetObjectItemCaseSensitive(input,"speculative")) {
        Line line{victory-3};
        line.count = 3;
        auto state = b;
        for (int i=0;i<3;++i) {
            const auto cmd = wire::command(s,cJSON_GetArrayItem(fake,i));
            const auto step = resolve(state,cmd,ids);
            assert(step.status==Status::completed);
            line.moves[i] = {cmd.action,{}};
            state = step.state;
        }
        assert(won(state.result,b.actor));
        adversary(b,ids,line,false);
        return;
    }
    const auto full = probe(b,ids);
    const auto last = Clock::tick;
    assert(full.stop==Stop::none && full.status==Selection::completed && full.iterations.size()==3);
    assert(full.verification==Verification::reply_win && !full.proof.empty() && !full.estimate);
    const auto mark = full.iterations.back().elapsed_us/1000;
    const auto used = full.iterations.back().counts.resolutions;
    assert(last>mark && full.counts.resolutions-used==full.replay_work);
    adversary(b,ids,full.selected,true);
    for (Total i=mark;i<=last;++i) {
        auto dropped = probe(b,ids,i,true);
        assert(dropped.stop==Stop::cancelled && dropped.proof.empty() && !dropped.selected.count);
        assert(dropped.iterations.empty() && dropped.tables.empty() && !dropped.scored && !dropped.replay_work);
        ++cancels;
        if (i==mark) continue;
        preserved(full,probe(b,ids,i),Stop::clock);
        ++times;
    }
    for (int i=used;i<full.counts.resolutions;++i) {
        const auto stopped = probe(b,ids,-1,false,i);
        preserved(full,stopped,Stop::work);
        assert(stopped.counts.resolutions==i && stopped.replay_work==i-used);
        ++cuts;
    }
    const auto just = probe(b,ids,last+1,false,full.counts.resolutions);
    assert(just.stop==Stop::none && just.verification==Verification::reply_win && just.proof.size()==full.proof.size());
    ++cases;
}
} // namespace

int main() {
    auto input = wire::parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    std::thread worker([&] {
        const cJSON *item = nullptr;
        cJSON_ArrayForEach(item,input.get()) test(item);
    });
    worker.join();
    std::cout << "{\"positions\":" << cases << ",\"adversarial\":" << adversarial_trials << ",\"false_lines\":" << spoils
              << ",\"clock\":" << times << ",\"cancel\":" << cancels << ",\"work\":" << cuts << "}\n";
}
