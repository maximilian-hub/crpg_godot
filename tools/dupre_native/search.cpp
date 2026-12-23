#include "search.hpp"
#include <algorithm>
#include <cstdlib>

namespace dupre {
void Line::prepend(Plan plan) {
    if (count >= static_cast<int>(moves.size())) throw Stop::unsupported;
    for (int i = count; i > 0; --i) moves[i] = moves[i-1];
    moves[0] = plan;
    ++count;
}

namespace {
constexpr int infinity = 2000000;

struct Window {
    int lo = -infinity, hi = infinity;
    bool maximize;
    bool update(Line &best, const Line &child) {
        if (!best.count || (maximize ? child.score > best.score : child.score < best.score)) best = child;
        if (maximize) lo = std::max(lo,best.score);
        else hi = std::min(hi,best.score);
        return lo >= hi;
    }
    Bound bound(int v) const {
        return v <= lo ? Bound::upper : v >= hi ? Bound::lower : Bound::exact;
    }
};

struct Engine {
    const Board &root;
    IdSupply ids;
    Limits limits;
    Search out{};
    Actions legal{};

    void poll() const {
        if (limits.cancel && limits.cancel->load(std::memory_order_relaxed)) throw Stop::cancelled;
        if (limits.deadline != Clock::time_point::max() && Clock::now() >= limits.deadline)
            throw Stop::clock;
    }

    // A work interruption can return an earlier decision. Unknown rules or
    // a cancelled request invalidate the whole request, including old scores.
    Step apply(const Board &b, const Command &cmd) {
        poll();
        if (limits.work >= 0 && out.counts.resolutions >= limits.work) throw Stop::work;
        ++out.counts.resolutions;
        if (cmd.answer != Prompt::none) ++out.choices;
        Step step = resolve(b,cmd,ids);
        if ((step.status != Status::completed && step.status != Status::pending) ||
            step.state.streams != root.streams) throw Stop::unsupported;
        return step;
    }

    Step answer(const Board &b) {
        const Choice &c = b.choice;
        const bool raise = c.kind == Prompt::raise_dead;
        if (!raise || c.count > 1) ++out.assumed[static_cast<int>(c.owner)][raise];
        Step next = apply(b,policy(b));
        ++out.policy_choices;
        return next;
    }

    Line frontier(const Board &b, const Window &w) {
        Line value{evaluate(b,root.actor,3)};
        auto &e = out.extension;
        // A win can only improve the current actor's value. Skip the test
        // only when even the static score already cuts off in that direction.
        if (std::abs(value.score) < victory - 4 &&
            (w.maximize ? value.score >= w.hi : value.score <= w.lo)) {
            ++e.skipped;
            return value;
        }
        ++e.tested;
        const Piece *k = threatened(b);
        if (!k) return value;
        ++e.lists;
        Actions actions;
        generate(b,actions);
        for (Action a : actions) {
            if (!candidate(b,a,*k)) continue;
            Step step = apply(b,Command{a});
            ++e.resolutions;
            if (step.status == Status::pending) ++e.pending;
            else if (won(step.state.result,b.actor)) {
                ++e.wins;
                value.score = evaluate(step.state,root.actor,4);
                value.prepend({a,{}});
                return value;
            } else ++e.nonwins;
        }
        return value;
    }

    bool refuted(const Plan &plan) const {
        for (const Veto &v : out.vetoes) if (v.root == plan) return true;
        return false;
    }

    // Branch the moving pawn's own promotion inside this primary. Other
    // prompts are conditional on the existing policy, even for the opponent.
    Line explore(const Board &b, Action a, int left, int ply, Window w, Plan first) {
        const Step step = apply(b,Command{a});
        const auto &c = step.state.choice;
        const bool branch = c.kind == Prompt::promotion && c.caller == a.id && c.owner == b.actor;
        if (branch) ++out.prompts;
        const int n = branch ? promotions.size() : 1;
        Line best;
        for (int i = 0; i < n; ++i) {
            Plan plan{a,{}};
            const Board *settled = &step.state;
            Step continuation;
            if (branch) {
                plan.promotion = promotions[i];
                continuation = apply(*settled,Command{{},Prompt::promotion,promotions[i]});
                settled = &continuation.state;
            }
            while (settled->choice.kind != Prompt::none) {
                continuation = answer(*settled);
                settled = &continuation.state;
            }
            if (ply == 1 && !w.maximize && won(settled->result,b.actor) && !refuted(first))
                out.vetoes.push_back({first,plan});
            poll();
            Line child = visit(*settled,left-1,ply+1,w,ply == 0 ? plan : first);
            child.prepend(plan);
            if (w.update(best,child)) {
                out.pruned += n - i - 1;
                break;
            }
        }
        return best;
    }

    Line visit(const Board &b, int left, int ply, Window w, Plan first) {
        w.maximize = b.actor == root.actor;
        const bool witness = ply == 3 && left == 0 && b.result == Result::ongoing;
        if (!witness) ++out.counts.nodes;
        poll();
        if (!left || b.result != Result::ongoing) {
            Line value = witness ? frontier(b,w) : Line{evaluate(b,root.actor,ply)};
            poll();
            if (witness) ++out.counts.nodes;
            ++out.counts.leaves;
            return value;
        }
        Actions actions;
        generate(b,actions);
        if (actions.empty()) throw Stop::unsupported;
        Line best;
        for (const Ranked &r : rank(b,actions)) {
            poll();
            if (!ply && (limits.work < 0 || out.counts.resolutions < limits.work))
                out.started.push_back({r.action,{}});
            Line child = explore(b,r.action,left,ply,w,first);
            poll();
            if (!ply) out.tables.back().push_back({child.moves[0],child.score,w.bound(child.score)});
            if (w.update(best,child)) {
                ++out.counts.cutoffs;
                break;
            }
        }
        return best;
    }

    bool verify(const Line &line) {
        if (line.score != victory-1 || line.count != 1 || line.moves[0].promotion) return false;
        for (const Row &r : out.tables.back()) {
            if (r.bound != Bound::exact || r.score != line.score || !(r.plan == line.moves[0])) continue;
            Step step = apply(root,Command{r.plan.action});
            out.verification = Verification::rejected;
            poll();
            if (step.status != Status::completed || !won(step.state.result,root.actor)) return false;
            out.verification = Verification::won;
            return true;
        }
        return false;
    }

    void fallback() {
        out.status = Selection::fallback;
        const Row *best = nullptr;
        if (!out.iterations.empty()) {
            for (const Row &r : out.tables[out.iterations.size()-1])
                if (r.bound == Bound::exact && !refuted(r.plan) && (!best || r.score > best->score)) best = &r;
        }
        out.selected = {};
        out.scored = false;
        if (best) {
            out.selected.prepend(best->plan);
            return;
        }
        int high = -infinity;
        Plan plan{legal.front(),{}};
        for (Action a : legal) {
            if (refuted({a,{}}) || refuted({a,Type::queen})) continue;
            const int v = priority(root,a);
            if (v > high) {
                high = v;
                plan = {a,{}};
            }
        }
        if (high == -infinity) out.status = Selection::refuted;
        out.selected.prepend(plan);
    }

    void handoff() {
        if (out.stop == Stop::none) return;
        out.status = Selection::last;
        const int depth = static_cast<int>(out.iterations.size());
        if (!depth || (depth == 1 && refuted(out.selected.moves[0]))) return fallback();
        // A partial comparison needs two exact scores at the same depth.
        // It never publishes an iteration score or adds depth credit.
        if (depth < 2 || int(out.tables.size()) != depth+1 ||
            std::abs(out.selected.score) >= victory-depth) return;
        const Row *prior = nullptr, *best = nullptr;
        for (const Row &r : out.tables.back()) {
            if (r.bound != Bound::exact) continue;
            if (r.plan == out.selected.moves[0]) prior = &r;
            if (!best || r.score > best->score) best = &r;
        }
        if (!prior || best->score <= prior->score || refuted(best->plan)) return;
        out.pair = Pair{depth+1,int(out.tables.back().size()),*prior,*best};
        out.status = Selection::partial;
        out.selected = {};
        out.selected.prepend(best->plan);
        out.scored = false;
    }

    void run() {
        const auto begin = Clock::now();
        if (limits.depth < 1 || limits.depth > 3 || limits.work < -1) throw Stop::unsupported;
        generate(root,legal);
        if (legal.empty()) throw Stop::unsupported;
        for (int depth = 1; depth <= limits.depth; ++depth) {
            out.tables.emplace_back();
            out.started.clear();
            const Line line = visit(root,depth,0,{-infinity,infinity,true},{});
            poll();
            if (out.tables.back().size() != legal.size()) throw Stop::unsupported;
            out.iterations.push_back({out.counts,line,
                std::chrono::duration_cast<std::chrono::microseconds>(Clock::now()-begin).count()});
            out.selected = line;
            out.scored = true;
            if (depth == 1 && limits.depth > 1 && verify(line)) break;
        }
    }
};
} // namespace

Search search(const Board &root, const IdSupply &ids, const Limits &limits) {
    Engine engine{root,ids,limits};
    try {
        engine.run();
    } catch (Stop stop) {
        if (stop == Stop::unsupported || stop == Stop::cancelled) engine.out = {};
        engine.out.stop = stop;
        if (stop == Stop::work || stop == Stop::clock) engine.handoff();
    }
    return std::move(engine.out);
}
} // namespace dupre
