// Test-only clock. Deadline, work and cancellation dominate the pacing
// rule, including cancellation on the final timestamp before returning.
#include "search.hpp"
#include "search_json.hpp"
#include <cassert>
#include <iostream>
#include <iterator>
#include <thread>

using namespace dupre;

namespace {
int cuts=0, drops=0, hard=0, goals=0;
Search probe(const Board &b,IdSupply ids,int target,Total cut=-1,bool cancel=false,int work=-1) {
    Clock::tick=-1;
    Clock::interrupt=cancel ? cut : -1;
    Clock::cancelled=false;
    Limits limits;
    limits.depth=7;
    limits.target=target;
    limits.work=work;
    limits.cancel=&Clock::cancelled;
    limits.deadline=Clock::at(cut>=0 && !cancel ? cut : 1000000000);
    limits.retained_wins=limits.offline_wraith=true;
    return search(b,ids,limits);
}

void validate(const Search &r,const Search &full,size_t depth) {
    assert(r.iterations.size()==depth);
    for (size_t i=0;i<depth;++i) {
        const auto &a=r.iterations[i], &b=full.iterations[i];
        assert(a.counts.resolutions==b.counts.resolutions && a.line.moves==b.line.moves);
        assert(a.line.score==b.line.score && a.line.count==b.line.count);
        const auto &x=r.tables[i], &y=full.tables[i];
        assert(x.size()==y.size());
        for (size_t j=0;j<x.size();++j)
            assert(x[j].bound==y[j].bound && x[j].score==y[j].score && x[j].plan==y[j].plan);
    }
}

void test(wire::Snapshot s) {
    const auto ids=wire::reserve_ids(s,64);
    const auto &b=s.board;
    const auto full=probe(b,ids,0);
    assert(full.stop==Stop::none && full.iterations.size()==7 && !full.estimate);
    const auto used=[&](int d){return full.iterations[d-1].counts.resolutions;};
    const auto next=[&](int d){return (used(d)*used(d-1)+used(d-2)-1)/used(d-2);};
    for (int d : {5,6}) {
        const int target=d==5 ? 1 : static_cast<int>(next(5));
        const auto paced=probe(b,ids,target);
        validate(paced,full,d);
        assert(paced.stop==Stop::none && paced.status==Selection::completed);
        assert(paced.estimate==(used(d)>=target ? used(d) : next(d)));
        assert(paced.scored && paced.tables.size()==static_cast<size_t>(d) && !paced.pair);
        ++goals;
        const auto from=full.iterations[d-2].elapsed_us/1000;
        const auto to=full.iterations[d-1].elapsed_us/1000;
        for (auto tick : {from+1,(from+to)/2,to-1,to}) {
            const auto dropped=probe(b,ids,target,tick,true);
            assert(dropped.stop==Stop::cancelled && !dropped.estimate && !dropped.selected.count);
            assert(dropped.iterations.empty() && dropped.tables.empty() && !dropped.pair);
            ++drops;
            if (tick==to) continue; // the completed iteration is stamped here
            const auto expired=probe(b,ids,target,tick);
            assert(expired.stop==Stop::clock && !expired.estimate);
            validate(expired,full,d-1);
            ++cuts;
        }
        for (int work : {int(used(d)-1),int(used(d)),int(used(d)+1)}) {
            auto limited=probe(b,ids,target,-1,false,work);
            if (work<used(d)) {
                assert(limited.stop==Stop::work && !limited.estimate);
                validate(limited,full,d-1);
            } else {
                assert(limited.stop==Stop::none && limited.estimate==paced.estimate);
                validate(limited,full,d);
            }
            ++hard;
        }
    }
}
} // namespace

int main() {
    auto input=wire::parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    std::thread worker([&] {
        const cJSON *p=nullptr;
        cJSON_ArrayForEach(p,input.get()) test(wire::decode(p,false));
    });
    worker.join();
    std::cout << "{\"clock\":" << cuts << ",\"cancel\":" << drops << ",\"work\":" << hard
              << ",\"targets\":" << goals << "}\n";
}
