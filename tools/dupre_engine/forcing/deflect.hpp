// Included in the isolated search.cpp after Engine. Use the same horizon,
// frontier, move ordering and memo table as the completed comparison.
constexpr int attack_budget=126976;
constexpr int second_budget=1000000;
constexpr int max_gap=10;

bool exposed(const Engine &e) {
    const auto &l=e.limits;
    const auto &r=e.out;
    if (!r.estimate || !l.witness || !l.retained_wins || l.target!=1500000 ||
        l.depth!=9 || l.pace_from!=7 || l.work!=-1 || l.opening || l.visits ||
        r.status!=Selection::completed || r.stop!=Stop::none || !r.scored ||
        r.book || r.varied || r.verification!=Verification::none ||
        r.selected.count<2 || std::abs(r.selected.score)>=victory-max_depth-1)
        return false;
    const auto d=r.iterations.size();
    if (d<7 || d>8 || r.tables.size()!=d) return false;
    const auto used=r.counts.resolutions-r.variation_work;
    const auto before=r.iterations[d-2].counts.resolutions;
    const auto earlier=r.iterations[d-3].counts.resolutions;
    if (used>=3000000 || earlier<=0 || used*before>3000000*earlier) return false;
    int ours=0;
    for (int i=0;i<e.root.count;++i) {
        const auto &p=e.root.pieces[i];
        if (p.side!=e.root.actor || !king(p.type)) continue;
        if (++ours>1 || p.max_hp<=1 || p.hp!=1) return false;
    }
    return ours==1;
}

// Return true only for a resolved handoff with an actual attempted search.
// A missing certificate is never recorded as a proof that the move holds.
bool investigate(const Engine &e,const Line &line,Attack &a,Clock::time_point end,int budget) {
    const auto &own=line.moves[0];
    if (line.count<2 || own.promotion || own.grant) return false;
    continuation::Cost cost{end,e.limits.cancel};
    cost.poll();
    auto next=resolve(e.root,Command{own.action},e.ids);
    ++a.project;
    const auto &b=next.state;
    if (next.status!=Status::completed || b.actor==e.root.actor ||
        b.result!=Result::ongoing || b.choice.kind!=Prompt::none ||
        b.next_id!=e.root.next_id || b.streams!=e.root.streams) return false;
    Line prediction{};
    prediction.count=1;
    prediction.score=victory-1;
    prediction.moves[0]=line.moves[1];
    try {
        auto plan=continuation::confirm(cost,b,e.ids,prediction,budget);
        cost.poll();
        if (plan) {
            a.latest=plan->latest;
            a.tokens=std::move(plan->route);
        }
    } catch (const continuation::Halt &) {
        a.work=cost.work;
        a.audit=cost.audit;
        throw;
    }
    a.work=cost.work;
    a.audit=cost.audit;
    return a.work>0;
}

void runner_up(Engine &e,Review &review,Clock::time_point end) {
    const auto &base=e.out;
    const int depth=int(base.iterations.size());
    auto rows=base.tables.back();
    for (const auto &r:rows)
        if (r.bound==Bound::lower || r.score>base.selected.score) throw Stop::unsupported;
    std::stable_sort(rows.begin(),rows.end(),[](const Row &a,const Row &b) {
        return a.score>b.score;
    });
    // No further ordinary iterations run after this point. Reuse the
    // populated table without adding the new counters to any earlier ply.
    Engine sub{e.root,e.ids,e.limits};
    sub.table=std::move(e.table);
    sub.history=e.history;
    sub.out.iterations=base.iterations;
    sub.limits.deadline=end;
    sub.limits.work=e.limits.fault==3 ? 1 : second_budget;
    sub.limits.searched=nullptr;
    Replies replies{};
    int alpha=base.selected.score-max_gap-1;
    Line best{};
    try {
        for (const auto &r:rows) {
            if (r.score<=alpha) break;
            if (r.plan.action==base.selected.moves[0].action) continue;
            ++review.probes;
            auto child=sub.explore(e.root,r.plan.action,depth,0,{alpha,infinity,true},{},replies);
            sub.poll();
            // A fail-low may return a loose upper bound. Only compare
            // exact improvements and check them against the old bound.
            if (child.score<=alpha) continue;
            if (child.score>r.score || !child.count || sub.refuted(child.moves[0]) ||
                e.refuted(child.moves[0])) throw Stop::unsupported;
            alpha=child.score;
            best=child;
        }
    } catch (Stop) {
        review.work=sub.out.counts.resolutions;
        throw;
    }
    review.work=sub.out.counts.resolutions;
    if (best.count && std::abs(best.score)<victory-max_depth-1) review.backup=best;
}

void reconsider(Engine &e) {
    if (!exposed(e)) return;
    using namespace std::chrono;
    const auto start=Clock::now();
    auto end=e.limits.deadline;
    if (end!=Clock::time_point::max()) {
        if (start+milliseconds(20)>=end) return;
        end=std::min(end-milliseconds(20),start+milliseconds(1250));
    }
    const int fault=e.limits.fault; // injectable only from the test driver
    if (fault==1) end=start;
    auto &v=e.out.review.emplace();
    v.original=e.out.selected;
    try {
        if (investigate(e,v.original,v.first,end,fault==2 ? 0 : attack_budget) &&
            v.first.latest) {
            if (e.limits.interrupt) *e.limits.interrupt=true;
            runner_up(e,v,end);
            if (v.backup.count && investigate(e,v.backup,v.second,fault==4 ? start : end,attack_budget) &&
                !v.second.latest) {
                continuation::Cost gate{fault==5 ? start : end,e.limits.cancel};
                gate.poll();
                v.changed=true;
                e.out.selected=v.backup;
            }
        }
    } catch (const continuation::Halt &) { v.incomplete=true; }
      catch (const continuation::Rejected &) { v.incomplete=true; }
      catch (Stop) { v.incomplete=true; }
    // The enclosing search still revokes the entire result on cancellation.
    v.us=duration_cast<microseconds>(Clock::now()-start).count();
}
