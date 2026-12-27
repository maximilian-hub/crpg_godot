#include "search.hpp"
#include "memo.hpp"
#include "lookup.hpp"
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

// Each parent remembers at most one full route per actor. A pass can
// give the same player another primary, so ply parity is insufficient.
using Replies = std::array<std::optional<Action>,2>;

struct Engine {
    const Board &root;
    IdSupply ids;
    Limits limits;
    Search out{};
    CutHistory history{};
    memo::Table table{};
    Actions legal{};
    bool compound{};
    // A descendant always uses a larger ply, even after a forced pass.
    // Parent vectors remain valid through promotions and re-searches.
    struct Scratch {
        Actions moves;
        std::vector<Ranked> ranked;
        Step child;
    };
    std::array<Scratch,max_depth+1> lists{};

    void poll() const {
        if (limits.cancel && limits.cancel->load(std::memory_order_relaxed)) throw Stop::cancelled;
        if (limits.deadline != Clock::time_point::max() && Clock::now() >= limits.deadline)
            throw Stop::clock;
    }

    // A work interruption can return an earlier decision. Unknown rules or
    // a cancelled request invalidate the whole request, including old scores.
    void begin(const Command &cmd) {
        poll();
        if (limits.work >= 0 && out.counts.resolutions >= limits.work) throw Stop::work;
        ++out.counts.resolutions;
        if (cmd.answer != Prompt::none) ++out.choices;
    }

    void validate(const Step &step) {
        if (limits.searched && out.counts.resolutions == 1) *limits.searched = true;
        if ((step.status != Status::completed && step.status != Status::pending) ||
            step.state.streams != root.streams) throw Stop::unsupported;
    }

    Step apply(const Board &b, const Command &cmd) {
        begin(cmd);
        Step step = resolve(b,cmd,ids);
        validate(step);
        return step;
    }

    const Step &generated(const Board &b, Action a, int ply) {
        begin(Command{a});
        Step &step = lists[ply].child;
        detail::generated_into(step,b,a,ids);
        validate(step);
        return step;
    }

    Step answer(const Board &b) {
        const Choice &c = b.choice;
        if (c.kind == Prompt::promotion || c.kind == Prompt::grant || c.count > 1)
            ++out.assumed[static_cast<int>(c.owner)][static_cast<int>(c.kind)-1];
        Step next = apply(b,policy(b));
        ++out.policy_choices;
        return next;
    }

    Line frontier(const Board &b, const Window &w, int ply) {
        Line value{evaluate(b,root.actor,ply)};
        auto &e = out.extension;
        // A win can only improve the current actor's value. Skip the test
        // only when even the static score already cuts off in that direction.
        if (std::abs(value.score) < victory - ply - 1 &&
            (w.maximize ? value.score >= w.hi : value.score <= w.lo)) {
            ++e.skipped;
            return value;
        }
        ++e.tested;
        const auto test = threatened(b);
        if (!test.target) return value;
        ++e.lists;
        auto &actions = lists[ply].moves;
        generate(b,actions);
        for (Action a : actions) {
            if (!candidate(b,a,test)) continue;
            const Step &step = generated(b,a,ply);
            ++e.resolutions;
            if (step.status == Status::pending) ++e.pending;
            else if (won(step.state.result,b.actor)) {
                ++e.wins;
                value.score = evaluate(step.state,root.actor,ply+1);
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

    // The primary actor also selects their promotion or Quarterly grant.
    // Resolve the prompt inside this ply and retain the best full plan.
    // Other prompts still depend on policy, including opposing reactions.
    Line explore(const Board &b, Action a, int left, int ply, Window w, Plan first, Replies &replies) {
        const Step &step = generated(b,a,ply);
        if (!ply && limits.opening && a == *limits.opening &&
            (step.state.choice.kind != Prompt::none || step.state.actor == b.actor ||
             step.state.result != Result::ongoing))
            compound = true;
        const auto &c = step.state.choice;
        const bool own = c.caller == a.id && c.owner == b.actor;
        const bool promote = own && c.kind == Prompt::promotion;
        const bool grant = own && c.kind == Prompt::grant;
        auto options = grant_options;
        if (promote) ++out.prompts;
        if (grant) {
            ++out.grant_prompts;
            // Use the old policy as a first guess only. Compare the other
            // options even when the recipient already has this movement.
            const Type preferred = policy(step.state).selection;
            auto it = std::find(options.begin(),options.end(),preferred);
            if (it == options.end()) throw Stop::unsupported;
            std::rotate(options.begin(),it,it+1);
        }
        const int n = promote ? promotions.size() : grant ? options.size() : 1;
        Line best;
        for (int i = 0; i < n; ++i) {
            Plan plan{a,{}};
            const Board *settled = &step.state;
            // Most actions settle immediately. Only create another
            // board when the resolver actually needs a second command.
            std::optional<Step> continuation;
            if (promote || grant) {
                const Type selected = promote ? promotions[i] : options[i];
                if (promote) plan.promotion = selected;
                else plan.grant = selected;
                continuation = apply(*settled,Command{{},c.kind,selected});
                if (grant) ++out.grant_answers;
                settled = &continuation->state;
            }
            const bool direct = settled->choice.kind == Prompt::none;
            while (settled->choice.kind != Prompt::none) {
                continuation = answer(*settled);
                settled = &continuation->state;
            }
            if (ply == 1 && !w.maximize && won(settled->result,b.actor) && !refuted(first))
                out.vetoes.push_back({first,plan});
            poll();
            Line child = visit(*settled,left-1,ply+1,w,ply == 0 ? plan : first,replies);
            child.prepend(plan);
            if (w.update(best,child)) {
                if (grant) out.grant_pruned += n - i - 1;
                else out.pruned += n - i - 1;
                break;
            }
            // The first child is the static score only if no winning
            // reply was appended. A later opponent witness can only
            // hurt the mover. The preferred answer wins a static tie.
            if (!i && grant && left==1 && direct && child.count==1 &&
                    grant_at_ceiling(step.state,*settled)) {
                out.grant_pruned += n - 1;
                out.grant_skips += n - 1;
                break;
            }
        }
        return best;
    }

    // After two plies we can compare exact alternatives on interruption.
    // If it left a one-HP king beside its pursuer, try the king's moves
    // next, preserving their order and the penalty for lethal contact.
    void compare_escape(std::vector<Ranked> &ordered) const {
        const Wraith *shot = order_hints(root).contact;
        const Action prior = out.selected.moves[0].action;
        if (!shot || shot->target == prior.id) return;
        const Square at = root.find(shot->target)->at;
        if (std::abs(row(shot->at)-row(at)) > 1 || std::abs(col(shot->at)-col(at)) > 1) return;
        const auto it = std::find_if(ordered.begin(),ordered.end(),
            [&](const Ranked &r) { return r.action == prior; });
        if (it == ordered.end()) throw Stop::unsupported;
        std::rotate(ordered.begin(),it,it+1);
        std::stable_partition(ordered.begin()+1,ordered.end(),[&](const Ranked &r) {
            return r.action.id == shot->target && r.action.kind == Kind::move && r.priority >= 0;
        });
    }

    Line visit(const Board &b, int left, int ply, Window w, Plan first, Replies &siblings) {
        w.maximize = b.actor == root.actor;
        const bool witness = limits.witness && ply >= 3 && left == 0 && b.result == Result::ongoing;
        if (!witness) ++out.counts.nodes;
        poll();
        if (!left || b.result != Result::ongoing) {
            Line value = witness ? frontier(b,w,ply) : Line{evaluate(b,root.actor,ply)};
            poll();
            if (witness) ++out.counts.nodes;
            ++out.counts.leaves;
            return value;
        }
        // Root action coverage and first-reply vetoes require an
        // actual traversal. Only a completed result with the same
        // state, side and horizon can answer an interior node.
        const auto initial = w;
        const bool remember = memo::Table::eligible(ply,left,out.counts.resolutions);
        std::uint64_t tag = 0;
        if (remember) {
            tag = memo::address(b,ply,left);
            if (const auto *saved = table.read(tag,b,ply,left,w.lo,w.hi,out.memo))
                return saved->line;
        }
        Line best;
        Replies replies{};
        auto &hint = siblings[static_cast<int>(b.actor)];
        auto &stats = out.replies;
        const bool bounded = w.maximize ? w.hi < infinity : w.lo > -infinity;
        // Revalidate the exact command using the piece generator. A hint is
        // never a score. Only an ordinary alpha-beta cutoff saves the list.
        // If a new route to a terminal win may have opened, give the
        // normal tactical order a chance before reusing a costlier line.
        if (ply && bounded && hint && (left == 1 || !threatened(b).target)) {
            ++stats.probes;
            if (dupre::legal(b,*hint)) {
                ++stats.matches;
                Line child = explore(b,*hint,left,ply,w,first,replies);
                poll();
                if (w.update(best,child)) {
                    ++out.counts.cutoffs;
                    ++stats.early_cuts;
                    history.adjust(*hint,left,true);
                    if (remember) table.store(tag,b,ply,left,initial.bound(best.score),best,out.memo);
                    return best;
                }
            }
        }
        auto &actions = lists[ply].moves;
        generate(b,actions);
        if (actions.empty()) throw Stop::unsupported;
        stats.generated += actions.size();
        if (best.count) {
            // Preserve all other occurrences, even identical grant routes.
            const auto used = std::find(actions.begin(),actions.end(),*hint);
            if (used == actions.end()) throw Stop::unsupported;
            actions.erase(used);
        }
        stats.ranked += actions.size();
        auto &ordered = lists[ply].ranked;
        rank_into(b,actions,ply ? &history : nullptr,ordered,ply!=0);
        if (!ply && out.iterations.size() >= 2 && b.pursuit.count) compare_escape(ordered);
        // An upper bound equal to the leader is not proof of a tie.
        // Search the previous best primary with a full window, then
        // require an actual improvement. Do not drop duplicate grants.
        const bool prefer = !ply && limits.opening && left >= 4 && left <= 6 && !compound &&
                            !refuted({*limits.opening,{}});
        if (!ply && (prefer || (out.iterations.size() >= 4 && !refuted(out.selected.moves[0])))) {
            const Action prior = prefer ? *limits.opening : out.selected.moves[0].action;
            auto it = std::find_if(ordered.begin(),ordered.end(),[&](const Ranked &r) {
                return r.action == prior;
            });
            if (it == ordered.end()) throw Stop::unsupported;
            if (it != ordered.begin()) std::rotate(ordered.begin(),it,it+1);
        }
        // A third summon dismisses the oldest pursuit before this
        // action's movement tick. Try preserving its progress first.
        // Every restart remains available to the ordinary search.
        if (!ply && left >= 4 && !limits.exact_roots && b.pursuit.replacement(b.actor)) {
            std::stable_partition(ordered.begin(),ordered.end(),[&](const Ranked &r) {
                const Action &a = r.action;
                if (a.kind != Kind::ability || b.at(a.from)->type != Type::wraith) return true;
                return false;
            });
        }
        for (const Ranked &r : ordered) {
            // A first-reply cutoff needs no further ordering. Each index
            // is unique. Re-sorting the tail restores the exact full order.
            if (ply && &r == ordered.data()+1)
                std::sort(ordered.begin()+1,ordered.end(),earlier);
            poll();
            if (!ply && (limits.work < 0 || out.counts.resolutions < limits.work))
                out.started.push_back({r.action,{}});
            const Window local = !ply && limits.exact_roots ? Window{-infinity,infinity,true} : w;
            // A later move only needs to beat the current bound. Scores are
            // integral. An improvement inside the original window needs a
            // fresh full search before use, including at the root.
            Window probe = local;
            // Get a quick first full comparison. A narrow miss and retry
            // in a shallow tree can cost more than the original probe.
            const bool scout = out.iterations.size() >= 3 && best.count && left>1 && local.hi-local.lo>1 &&
                               (ply || !limits.exact_roots);
            if (scout) {
                ++out.scouts;
                if (local.maximize) probe.hi = probe.lo+1;
                else probe.lo = probe.hi-1;
            }
            Line child = explore(b,r.action,left,ply,probe,first,replies);
            poll();
            if (scout && child.score > local.lo && child.score < local.hi) {
                ++out.retries;
                const auto start = out.counts.resolutions;
                const auto nested = out.retry_work;
                child = explore(b,r.action,left,ply,local,first,replies);
                out.retry_work = nested+out.counts.resolutions-start;
                poll();
            }
            if (!ply) out.tables.back().push_back({child.moves[0],child.score,local.bound(child.score)});
            if (w.update(best,child)) {
                if (ply) {
                    history.adjust(r.action,left,true);
                    for (const auto &previous : ordered) {
                        if (&previous == &r) break;
                        history.adjust(previous.action,left,false);
                    }
                }
                hint = r.action;
                ++out.counts.cutoffs;
                break;
            }
        }
        if (remember) table.store(tag,b,ply,left,initial.bound(best.score),best,out.memo);
        return best;
    }

    // Proofs use the checked resolver, including its stream and ID checks.
    // Charge every attempt to the same hard work and time limits as search.
    Step replay(const Board &b, Action action) {
        Step step = apply(b,Command{action});
        ++out.replay_work;
        poll();
        return step;
    }

    // A three-ply score is a reason to *try* a proof. Enumerate every
    // defense again. For the published variation require that exact finish.
    // Elsewhere any single legal, unconditional win suffices. The threat
    // screen can miss a proof, but cannot establish one.
    bool verify_replies(const Board &b, const Line &line) {
        if (line.moves[1].promotion || line.moves[2].promotion) return false;
        auto &defenses = lists[1].moves;
        auto &finishes = lists[2].moves;
        generate(b,defenses);
        if (defenses.empty()) return false;
        std::vector<WinningReply> proof;
        proof.reserve(defenses.size());
        bool principal = false;
        for (Action reply : defenses) {
            const Step step = replay(b,reply);
            const auto &next = step.state;
            if (step.status != Status::completed || next.choice.kind != Prompt::none) return false;
            const bool pv = reply == line.moves[1].action;
            if (next.result != Result::ongoing) {
                // Walking onto a Wraith, for example, can end the game now.
                if (pv || !won(next.result,root.actor)) return false;
                proof.push_back({reply,{}});
                continue;
            }
            if (next.actor != root.actor) return false;
            const auto test = threatened(next);
            if (!pv && !test.target) return false;
            generate(next,finishes);
            bool found = false;
            for (Action action : finishes) {
                if (pv ? !(action == line.moves[2].action) : !candidate(next,action,test)) continue;
                const Step last = replay(next,action);
                if (last.status != Status::completed || last.state.choice.kind != Prompt::none ||
                    !won(last.state.result,root.actor)) continue;
                proof.push_back({reply,action});
                found = true;
                break;
            }
            if (!found) return false;
            principal |= pv;
        }
        if (!principal || proof.size() != defenses.size()) return false;
        poll();
        out.proof = std::move(proof);
        out.verification = Verification::reply_win;
        return true;
    }

    // Return the one-based choice index used by the independent referee.
    // A released pawn's promotion is not a selection of the primary mover.
    static int choice_index(const Board &b, const Plan &plan) {
        const auto &c = b.choice;
        const auto &a = plan.action;
        if (plan.promotion.has_value() == plan.grant.has_value() ||
            c.owner != a.side || c.actor != a.side || c.caller != a.id ||
            c.released || c.phase != Phase::primary) return 0;
        const bool promote = plan.promotion.has_value();
        if (c.kind != (promote ? Prompt::promotion : Prompt::grant) ||
            a.kind != (promote ? Kind::move : Kind::ability)) return 0;
        const auto *piece = b.find(promote ? c.caller : c.recipient);
        if (!piece || piece->at != a.to || piece->side != a.side ||
            (promote && piece->type != Type::pawn)) return 0;
        const auto &options = promote ? promotions : grant_options;
        const Type selected = promote ? *plan.promotion : *plan.grant;
        const auto it = std::find(options.begin(),options.end(),selected);
        return it == options.end() ? 0 : int(it-options.begin())+1;
    }

    // There are exactly three commands, all belonging to the original
    // player. The ordinary verifier covers lines without a subchoice.
    bool verify_choice(const Line &line) {
        const auto &a = line.moves[0];
        const auto &b = line.moves[1];
        if (a.promotion.has_value() == a.grant.has_value() || b.promotion || b.grant ||
            a.action.side != root.actor || b.action.side != root.actor) return false;
        auto replay_command = [&](const Board &before, const Command &cmd) {
            Step step = apply(before,cmd);
            ++out.strategy_work;
            poll();
            return step;
        };
        const auto first = std::find(legal.begin(),legal.end(),a.action);
        if (first == legal.end()) return false;
        const Step prompt = replay_command(root,Command{a.action});
        if (prompt.status != Status::pending) return false;
        const int answer = choice_index(prompt.state,a);
        if (!answer) return false;
        const Step selected = replay_command(prompt.state,Command{{},prompt.state.choice.kind,
            a.promotion ? *a.promotion : *a.grant});
        const auto &next = selected.state;
        if (selected.status != Status::completed || next.choice.kind != Prompt::none ||
            next.result != Result::ongoing || next.actor != root.actor) return false;
        Actions moves;
        generate(next,moves);
        const auto last = std::find(moves.begin(),moves.end(),b.action);
        if (last == moves.end()) return false;
        const Step finish = replay_command(next,Command{b.action});
        if (finish.status != Status::completed || finish.state.choice.kind != Prompt::none ||
            !won(finish.state.result,root.actor)) return false;
        poll();
        out.strategy = {int(first-legal.begin())+1,answer,int(last-moves.begin())+1};
        out.verification = Verification::strategy_win;
        return true;
    }

    // Called only after all legal roots have been scored and the iteration
    // has been published. Never use a policy answer to complete this proof.
    bool verify_line(const Line &line, int depth) {
        const int extra = limits.witness && depth >= 3 ? 1 : 0;
        if (depth < 2 || depth >= limits.depth || line.count < 2 || line.count > depth+extra ||
            line.score != victory-line.count || refuted(line.moves[0])) return false;
        const auto &rows = out.tables.back();
        if (std::none_of(rows.begin(),rows.end(),[&](const Row &r) {
            return r.bound == Bound::exact && r.plan == line.moves[0] && r.score == line.score;
        })) return false;

        if (depth == 2 && line.count == 2 && !limits.exact_roots &&
            (line.moves[0].promotion || line.moves[0].grant))
            return verify_choice(line);

        // Re-resolve from the submitted board. apply charges the same budget
        // as search and rejects unsupported transitions and stream changes.
        Board b = root;
        for (int i = 0; i < line.count; ++i) {
            poll();
            const auto &p = line.moves[i];
            if (b.result != Result::ongoing || b.choice.kind != Prompt::none) return false;
            if (b.actor != root.actor)
                return i == 1 && depth >= 3 && line.count == 3 && !limits.exact_roots && verify_replies(b,line);
            if (p.promotion || !dupre::legal(b,p.action)) return false;
            const Step step = replay(b,p.action);
            if (step.status != Status::completed || step.state.choice.kind != Prompt::none) return false;
            b = step.state;
        }
        if (!won(b.result,root.actor)) return false;
        poll();
        out.verification = Verification::retained_win;
        return true;
    }

    // After ordinary search, try to certify the selected move against
    // every defense, including an opponent's prompts during our turn.
    // A successful proof gives an upper bound on the time to win.
    enum class Goal { win, defeat, delay };
    struct Strategy {
        Engine &engine;
        const Line &line;
        Total allowance;
        Goal objective = Goal::win;

        Total &spent() {
            return objective == Goal::win ? engine.out.strategy_work : engine.out.defense_work;
        }
        std::vector<int> tokens{};
        std::array<std::optional<Action>,max_depth> previous{};

        static Command option(const Choice &c, int index) {
            Command cmd{};
            cmd.answer = c.kind;
            if (c.kind == Prompt::promotion) cmd.selection = promotions[index];
            else if (c.kind == Prompt::grant) cmd.selection = grant_options[index];
            else cmd.target = c.targets[index];
            return cmd;
        }

        bool covers(const Board &b, int ply, int commands) {
            engine.poll();
            const auto root_side = engine.root.actor;
            const auto enemy = root_side == Side::black ? Side::white : Side::black;
            const bool hold = objective == Goal::delay;
            const auto side = objective == Goal::defeat ? enemy : root_side;
            const Choice &c = b.choice;
            const bool primary = c.kind == Prompt::none;
            if (primary && b.result != Result::ongoing)
                return hold ? !won(b.result,enemy) : won(b.result,side);
            if (primary && ply >= line.count-int(hold)) return hold;
            if (commands >= 32) return false;
            // A prompt of the proving side would need a controller answer.
            // Decline it here. Opposing prompts are enumerated in full.
            if (!primary && objective != Goal::win && c.owner == side) return false;
            // A root grant is part of the submitted command. Certify the
            // same option on the same target. A different grant may be
            // winning while the one we actually intend to send is not.
            if (!primary && c.owner == side) {
                const auto &root = line.moves[0];
                const auto *piece = b.find(c.recipient);
                if (commands != 1 || ply != 1 || c.kind != Prompt::grant ||
                        !root.grant || c.caller != root.action.id || !piece ||
                        piece->at != root.action.to || spent() >= allowance)
                    return false;
                auto it = std::find(grant_options.begin(),grant_options.end(),*root.grant);
                if (it == grant_options.end()) return false;
                const int index = int(it-grant_options.begin());
                const Step next = engine.apply(b,option(c,index));
                ++spent();
                tokens.push_back(index+1);
                if (covers(next.state,ply,commands+1)) return true;
                tokens.pop_back();
                return false;
            }
            const bool pick = primary && b.actor == side;
            Actions actions;
            if (primary) generate(b,actions);
            const int count = primary ? int(actions.size()) :
                c.kind == Prompt::grant ? int(grant_options.size()) :
                c.kind == Prompt::promotion ? int(promotions.size()) : int(c.count);
            if (!count) return false;
            std::vector<Ranked> ordered;
            if (pick) {
                ordered = rank(b,actions);
                auto prefer = [&](Action a) {
                    const auto it = std::find_if(ordered.begin(),ordered.end(),
                        [&](const Ranked &r) { return r.action == a; });
                    if (it == ordered.end()) return false;
                    std::rotate(ordered.begin(),it,it+1);
                    return true;
                };
                if (!prefer(line.moves[ply].action) && ply == 0) return false;
                if (previous[ply]) prefer(*previous[ply]);
            }
            const bool last = !hold && pick && ply+1 == line.count;
            const auto screen = last ? threatened(b) : WinScreen{};
            const auto mark = tokens.size();
            tokens.push_back(-count);
            for (int i = 0; i < (commands || !pick ? count : 1); ++i) {
                const int n = pick ? ordered[i].index : i;
                if (last && (!screen.target || !candidate(b,actions[n],screen))) continue;
                if (spent() >= allowance) break;
                const Step next = engine.apply(b,primary ? Command{actions[n]} : option(c,n));
                ++spent();
                if (!commands && objective == Goal::win && (line.moves[0].grant.has_value() !=
                        (next.state.choice.kind == Prompt::grant && next.state.choice.owner == side))) break;
                const bool ok = covers(next.state,ply+int(primary),commands+1);
                if (pick && ok) {
                    previous[ply] = actions[n];
                    tokens[mark] = n+1;
                    return true;
                }
                if (!pick && !ok) break;
                if (!pick && i+1 == count) return true;
            }
            tokens.resize(mark);
            return false;
        }
    };

    bool verify_strategy(const Line &line, int depth) {
        if (depth < 3 || depth >= limits.depth || limits.exact_roots || line.count < 3 ||
            line.count > max_depth || line.count > depth+int(limits.witness) ||
            line.score != victory-line.count || line.moves[0].promotion || refuted(line.moves[0])) return false;
        const auto &table = out.tables.back();
        if (std::none_of(table.begin(),table.end(),[&](const Row &r) {
            return r.bound == Bound::exact && r.plan == line.moves[0] && r.score == line.score;
        })) return false;
        // A failed earlier attempt cannot inflate a new allowance.
        const Total ordinary = out.counts.resolutions - out.strategy_work;
        Strategy strategy{*this,line,std::clamp<Total>(ordinary/4,64,65536)};
        if (!strategy.covers(root,0,0)) return false;
        poll();
        out.strategy = std::move(strategy.tokens);
        out.verification = Verification::strategy_win;
        return true;
    }

    // Finishing by N and holding through N-1 are different claims. A
    // successful pair fixes the longest possible resistance, including
    // the submitted move. Any uncovered branch resumes ordinary search.
    bool verify_defense(const Line &line, int depth) {
        if (depth >= limits.depth || limits.exact_roots || out.defense_work ||
            line.count != 2 || line.count > depth+int(limits.witness) ||
            line.score != line.count-victory || line.moves[0].grant || line.moves[0].promotion)
            return false;
        const auto &table = out.tables.back();
        if (std::none_of(table.begin(),table.end(),[&](const Row &r) {
            return r.bound == Bound::exact && r.plan == line.moves[0] && r.score == line.score;
        })) return false;
        const Total ordinary = out.counts.resolutions-out.strategy_work;
        // One defense and a winning reply normally cost two
        // commands per root. Allow spare checks and the selected move.
        const Total minimum = 4*static_cast<Total>(legal.size()) + 1;
        const Total fuel = std::clamp<Total>(std::max(ordinary/4,minimum),64,65536);
        Strategy force{*this,line,fuel,Goal::defeat};
        if (!force.covers(root,0,0)) return false;
        Strategy delay{*this,line,fuel,Goal::delay};
        if (!delay.covers(root,0,0)) return false;
        poll();
        out.force = std::move(force.tokens);
        out.delay = std::move(delay.tokens);
        out.verification = Verification::longest_defense;
        return true;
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

    // Last resort when no iteration is available. These are ordering
    // hints only. No extra resolution after a work or clock cutoff.
    int reserve_priority(Action a, const OrderHints &hints, const Piece *ours, const Piece *theirs) const {
        int value = priority(root,a,hints);
        if (!ours || !theirs) return value;
        const Piece &p = *root.at(a.from);
        if (a.kind == Kind::ability && p.type == Type::quarterly && p.hp == 1 && root.turn % 4)
            return -infinity+1; // the grant itself consumes the last HP
        if (theirs->type != Type::minotaur || theirs->stunned) return value;
        auto near = [&](Square at) {
            return std::max(std::abs(row(at)-row(theirs->at)),std::abs(col(at)-col(theirs->at))) <= 1;
        };
        if (a.to == theirs->at) {
            const int damage = a.kind == Kind::move ? p.power :
                p.type == Type::minotaur ? 2 : p.type == Type::arakne ? 1 : 0;
            if (damage >= theirs->hp) return value+20000;
            // Any friendly piece can provoke retaliation onto our king.
            if (damage && near(ours->at) && (ours->hp == 1 ||
                (ours->type == Type::minotaur && !ours->stunned && ours->hp <= theirs->hp-damage)))
                return -infinity+1;
        }
        // A one-HP king that simply waits next to the Minotaur also
        // loses on the reply. Check open walking squares against normal
        // attack geometry with the old origin vacated. No settlement.
        if (ours->hp == 1 && p.id == ours->id && a.kind == Kind::move && !root.at(a.to) &&
            near(ours->at) && !near(a.to) && value >= 0 && a.via == absent &&
            std::abs(col(a.from)-col(a.to)) <= 1 && std::abs(row(a.from)-row(a.to)) <= 1) {
            Board view = root;
            view.cells[a.from] = 0;
            bool clear = true;
            for (int i = 0; i < root.count; ++i) {
                const auto &enemy = root.pieces[i];
                if (enemy.side != ours->side && attacks(view,enemy,a.to)) { clear = false; break; }
            }
            if (clear) value += 15000;
        }
        // Prefer walking clear of a rival about to be hit by an
        // incoming mortar. A non-lethal strike leaves the king in place.
        if (root.mortar_count && p.id == ours->id && a.kind == Kind::move && !root.at(a.to)
            && near(ours->at) && !near(a.to) && value >= 0) {
            const auto entry = root.turn + (root.actor == Side::black);
            for (int i = 0; i < root.mortar_count; ++i) {
                const auto &m = root.mortars[i];
                auto covers = [&](Square at) {
                    const int dr = row(at)-row(m.anchor), dc = col(at)-col(m.anchor);
                    return dr >= 0 && dr < 2 && dc >= 0 && dc < 2;
                };
                if (m.owner == theirs->side && m.landing <= entry &&
                    covers(theirs->at) && !covers(a.to)) return value+5000;
            }
        }
        return value;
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
        const auto hints = order_hints(root);
        const Piece *ours = nullptr, *theirs = nullptr;
        for (int i = 0; i < root.count; ++i) {
            const auto &p = root.pieces[i];
            if (king(p.type)) (p.side == root.actor ? ours : theirs) = &p;
        }
        int high = -infinity;
        Plan plan{legal.front(),{}};
        for (Action a : legal) {
            if (refuted({a,{}}) || refuted({a,Type::queen})) continue;
            // The fallback has no searched option. Do not implicitly
            // reissue a losing grant through the default response.
            if (a.kind == Kind::ability && std::any_of(out.vetoes.begin(),out.vetoes.end(),
                    [&](const Veto &v) { return v.root.grant && v.root.action == a; })) continue;
            const int v = reserve_priority(a,hints,ours,theirs);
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

    // Check a pawn approaching promotion first. Otherwise try another
    // route for the same piece if the previous level left it in contention.
    int variation_priority(const Action &a) const {
        if (a.kind == Kind::move && root.at(a.from)->type == Type::pawn &&
                row(a.to) == (a.side == Side::white ? 1 : 6)) return 0;
        if (a.id == out.selected.moves[0].action.id) {
            const auto depth = out.iterations.size()-2;
            for (const Row &r : out.tables[depth])
                if (a == r.plan.action && r.score >= out.iterations[depth].line.score) return 1;
        }
        return 2;
    }

    // A tie alone cannot justify giving the opponent a free king hit.
    // Test every reply, even adverse prompt choices on either side.
    bool intact(const Board &b, const Piece &king_piece, int answers=0) {
        const Choice &c = b.choice;
        if (c.kind == Prompt::none) {
            const Piece *after = b.find(king_piece.id);
            return after && after->hp >= king_piece.hp;
        }
        if (answers >= 16) return false;
        const int n = c.kind == Prompt::grant ? int(grant_options.size()) :
                      c.kind == Prompt::promotion ? int(promotions.size()) : int(c.count);
        for (int i=0; i<n; ++i) {
            const Step next = apply(b,Strategy::option(c,i));
            if (!intact(next.state,king_piece,answers+1)) return false;
        }
        return n>0;
    }

    bool protected_route(const Plan &move) {
        const Piece *ours = nullptr;
        for (int i=0; i<root.count; ++i) {
            const Piece &p = root.pieces[i];
            if (p.side == root.actor && king(p.type)) ours = &p;
        }
        if (!ours) return false;
        const Step first = apply(root,Command{move.action});
        const Board &b = first.state;
        if (b.choice.kind != Prompt::none || b.result != Result::ongoing ||
                !intact(b,*ours)) return false;
        if (b.actor == root.actor) return true;
        Actions replies;
        generate(b,replies);
        for (Action reply : replies) {
            const Step next = apply(b,Command{reply});
            if (!intact(next.state,*ours)) return false;
        }
        return !replies.empty();
    }

    bool develop_rook() const {
        if (root.turn > 8 || root.count < 24 || root.pursuit.count || root.mortar_count ||
                root.stored[0].piece.id || root.stored[1].piece.id) return false;
        const Action &a = out.selected.moves[0].action;
        if (a.kind != Kind::move || a.via != absent || root.at(a.to) ||
                root.at(a.from)->type != Type::rook) return false;
        for (int i=0; i<root.count; ++i) {
            const Piece &p = root.pieces[i];
            if (p.side != root.actor && attacks(root,p,a.from)) return false;
        }
        return true;
    }

    int development(const Action &a) const {
        if (a.kind != Kind::move || a.via != absent || root.at(a.to)) return 0;
        const Piece &p = *root.at(a.from);
        if (p.moved || p.grant_count) return 0;
        const int home = root.actor == Side::white ? 7 : 0;
        const int file = col(a.from);
        if (row(a.from) == home && col(a.to) > 0 && col(a.to) < 7 &&
                (p.type == Type::bishop || p.type == Type::knight)) return 2;
        if (p.type == Type::pawn && (file == 3 || file == 4) && col(a.to) == file &&
                row(a.from) == (home == 7 ? 6 : 1)) {
            const auto *bishop = root.at(square(home,file == 3 ? 2 : 5));
            if (bishop && bishop->side == root.actor && bishop->type == Type::bishop) return 1;
        }
        return 0;
    }

    // Restrict this check to a quiet opening rook move. Each alternative
    // must be safe and tie at the final, actually completed depth.
    void confirm_development(int depth) {
        const auto order = rank(root,legal);
        const auto &leader = out.selected.moves[0].action;
        for (const Ranked &m : order)
            if (m.action == leader && (m.category || m.priority)) return;
        Replies replies{};
        for (int tier : {2,1}) for (const Row &r : out.tables.back()) {
            if (r.score != out.selected.score || development(r.plan.action) != tier) continue;
            if (limits.opening && r.plan.action == *limits.opening) continue;
            auto it = std::find_if(order.begin(),order.end(),[&](const Ranked &m) {
                return m.action == r.plan.action;
            });
            if (it==order.end() || it->category || it->priority) continue;
            if (confirm_alternative(r,depth,replies)) return;
        }
    }

    bool confirm_alternative(const Row &r,int depth,Replies &replies) {
        if (!protected_route(r.plan)) return false;
        const int score = out.selected.score;
        ++out.variation_probes;
        const Line check = explore(root,r.plan.action,depth,0,{score-1,score,true},{},replies);
        poll();
        if (check.score > score) throw Stop::unsupported;
        if (check.score != score || refuted(check.moves[0])) return false;
        out.selected = check;
        out.varied = true;
        return true;
    }

    // A completed root scored the selected move exactly and gave every
    // other candidate an upper bound. A fresh search of a tied upper
    // bound with [score-1, score] can supply the matching lower bound.
    // Keep both the full root table and its principal variation as
    // originally searched. Only the published choice may change.
    void confirm_tie(int depth, int count) {
        const int score = out.selected.score;
        const auto uses = [&](const Action &a) {
            return std::count(limits.tried.begin(),limits.tried.begin()+limits.visits,a);
        };
        Replies replies{};
        for (int n=0; n<count; ++n) for (int tier=0; tier<3; ++tier) {
            for (const Row &r : out.tables.back()) {
                if (r.score != score || uses(r.plan.action) != n ||
                        variation_priority(r.plan.action) != tier) continue;
                if (confirm_alternative(r,depth,replies)) return;
            }
        }
    }

    void vary(int depth) {
        // An accepted book move has already returned. A proposal the
        // ordinary search agreed with also keeps its exact choice.
        if (limits.opening && (compound || limits.visits ||
                out.selected.moves[0].action == *limits.opening)) return;
        if (depth < (limits.visits ? 7 : 6) || limits.exact_roots ||
                std::abs(out.selected.score) >= victory-max_depth-1) return;
        const int count = int(std::count(limits.tried.begin(),limits.tried.begin()+limits.visits,
                                         out.selected.moves[0].action));
        if (limits.visits ? !count : !develop_rook()) return;
        const Total start = out.counts.resolutions;
        if (start > 1000000000) return;
        // This additional work is optional. It shares every external
        // limit, including the original deadline and cancellation flag.
        const int cap = int(start + std::min<Total>(375000,start/2));
        const int original = limits.work;
        const bool capped = original < 0 || cap <= original;
        if (capped) limits.work = cap;
        try {
            if (limits.visits) confirm_tie(depth,count);
            else confirm_development(depth);
        } catch (Stop stop) {
            limits.work = original;
            out.variation_work = out.counts.resolutions-start;
            if (stop != Stop::work || !capped) throw;
            out.variation_limited = true;
        }
        limits.work = original;
        out.variation_work = out.counts.resolutions-start;
    }

    // Adjacent levels often alternate between many and few cutoffs.
    // Use the growth into the last level of matching parity. This is
    // a work estimate only, never permission to exceed a hard limit.
    bool enough(int depth) {
        if (!limits.target || depth < limits.pace_from || depth >= limits.depth) return false;
        const auto used = out.counts.resolutions;
        if (used >= limits.target) {
            out.estimate = used;
            return true;
        }
        // used < target <= 1e9. All three cumulative counters are
        // positive and nondecreasing, so this fits in signed 64 bits.
        const auto before = out.iterations[depth-2].counts.resolutions;
        const auto previous = out.iterations[depth-3].counts.resolutions;
        const auto next = (used*before + previous-1)/previous;
        if (next <= limits.target) return false;
        // Preserve integer precision over the JSON transport even
        // if a synthetic tree implies a wildly excessive estimate.
        out.estimate = std::min<Total>(next,9007199254740991LL);
        return true;
    }

    // A repertoire can remain active after a trade. Still let its
    // suggestion break ties, but spend the normal search budget once
    // either army no longer has a full complement of regular pieces.
    bool intact_starting_armies() const {
        if (root.count != 32) return false;
        for (Side side : {Side::white,Side::black}) {
            int pawns = 0, knights = 0, bishops = 0, rooks = 0, queens = 0;
            for (int i = 0; i < root.count; ++i) {
                const auto &p = root.pieces[i];
                if (p.side != side) continue;
                switch (p.type) {
                case Type::pawn: ++pawns; break;
                case Type::knight: ++knights; break;
                case Type::bishop: ++bishops; break;
                case Type::rook: ++rooks; break;
                case Type::queen: ++queens; break;
                default: break;
                }
            }
            if (pawns != 8 || knights != 2 || bishops != 2 || rooks != 2 || queens != 1) return false;
        }
        return true;
    }

    // Give a direct book move priority only after a complete comparison.
    // The observation from the other parity must be exact too. Neither a
    // partial root nor an upper bound equal to the best can earn a hit.
    bool accept_book(int depth) const {
        if (!limits.opening || compound || depth < 5 || depth > 6 || !intact_starting_armies()) return false;
        const Plan proposed{*limits.opening,{}};
        if (!(out.selected.moves[0] == proposed) || refuted(proposed)) return false;
        for (int i = depth-2; i < depth; ++i) {
            const Row &r = out.tables[i].front();
            const int best = out.iterations[i].line.score;
            if (r.bound != Bound::exact || !(r.plan == proposed) ||
                std::abs(best) >= victory-max_depth-1 || std::abs(r.score) >= victory-max_depth-1 ||
                best-r.score > (i == depth-1 ? 0 : 10)) return false;
        }
        return true;
    }

    // A solved primary consumes the same work as the checked resolver.
    // Do not publish an interrupted probe, credit a search iteration or
    // tell the game to end. Respond to each new position independently.
    bool solved_ending() {
        if (root.count > 3 || limits.opening || limits.exact_roots ||
            (limits.work >= 0 && limits.work < int(legal.size()) + 4)) return false;
        const int root_distance = ending::lookup(ending::index(root));
        if (root_distance == ending::invalid) return false;
        std::vector<Row> routes;
        routes.reserve(legal.size()+3);
        Line best{};
        best.score = -infinity;
        const auto consider = [&](Plan plan, const Step &s) {
            if (s.status != Status::completed) throw Stop::unsupported;
            const Board &child = s.state;
            int distance;
            if (child.result == Result::ongoing) {
                if (child.actor == root.actor) throw Stop::unsupported;
                const int reply = ending::lookup(ending::index(child));
                if (reply == ending::invalid) throw Stop::unsupported;
                distance = reply > 0 ? -1-reply : reply < 0 ? 1-reply : 0;
            } else {
                if (!won(child.result,root.actor)) throw Stop::unsupported;
                distance = 1;
            }
            const int score = ending::distance_score(distance);
            if (score > best.score) best = Line{score,{plan},1};
            ++out.counts.leaves;
            routes.push_back({plan,score,Bound::exact});
        };
        for (Action a : legal) {
            const Step first = apply(root,Command{a});
            if (first.status == Status::pending) {
                if (first.state.choice.kind != Prompt::promotion || first.state.choice.owner != root.actor)
                    throw Stop::unsupported;
                ++out.prompts;
                for (Type option : promotions)
                    consider(Plan{a,option},apply(first.state,Command{{},Prompt::promotion,option}));
            } else consider(Plan{a,{}},first);
        }
        poll();
        if (!best.count || best.score != ending::distance_score(root_distance)) throw Stop::unsupported;
        out.solution = std::move(routes);
        out.distance = root_distance;
        out.selected = best;
        out.scored = true;
        out.verification = Verification::tablebase;
        return true;
    }

    void run() {
        const auto begin = Clock::now();
        // A deadline or zero work can otherwise return an unsearched fallback.
        if (root.pursuit.present() && !limits.offline_wraith) throw Stop::unsupported;
        if (limits.depth < 1 || limits.depth > max_depth || limits.work < -1 ||
            limits.visits < 0 || limits.visits > int(limits.tried.size())) throw Stop::unsupported;
        if (limits.target < 0 || limits.target > 1000000000 ||
            limits.pace_from < 5 || limits.pace_from > max_depth ||
            (limits.pace_from != 5 && (!limits.target || limits.pace_from > limits.depth)) ||
            (limits.target && limits.exact_roots)) throw Stop::unsupported;
        generate(root,legal);
        if (legal.empty()) throw Stop::unsupported;
        if (solved_ending()) return;
        for (int depth = 1; depth <= limits.depth; ++depth) {
            out.tables.emplace_back();
            out.started.clear();
            Replies empty{};
            const Line line = visit(root,depth,0,{-infinity,infinity,true},{},empty);
            poll();
            if (out.tables.back().size() != legal.size()) throw Stop::unsupported;
            out.iterations.push_back({out.counts,line,
                std::chrono::duration_cast<std::chrono::microseconds>(Clock::now()-begin).count(),
                out.extension.resolutions,out.extension.wins,out.extension.skipped});
            out.selected = line;
            out.scored = true;
            if (depth == 1 && limits.depth > 1 && verify(line)) break;
            if (limits.retained_wins && verify_line(line,depth)) break;
            if (limits.retained_wins && verify_strategy(line,depth)) break;
            if (limits.retained_wins && verify_defense(line,depth)) break;
            if (accept_book(depth)) { out.book = true; break; }
            if (enough(depth) || depth == limits.depth) { vary(depth); break; }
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
    // The final poll reads the clock after the cancel flag. Check again
    // after publication and handoff. The worker still owns cancellation
    // after this point and must check the token before publishing a reply.
    if (limits.cancel && limits.cancel->load(std::memory_order_relaxed)) {
        engine.out = {};
        engine.out.stop = Stop::cancelled;
    }
    return std::move(engine.out);
}
} // namespace dupre
