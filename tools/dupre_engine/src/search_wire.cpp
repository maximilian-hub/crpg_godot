#include "search_wire.hpp"
#include "search_json.hpp"
#include "search.hpp"
#include <cmath>

namespace dupre::wire {
namespace {
int limit(const cJSON *input, const char *key, int low, int high) {
    const auto v = field(input,key);
    if (!cJSON_IsNumber(v) || v->valuedouble != v->valueint || v->valueint < low || v->valueint > high)
        throw std::invalid_argument(key);
    return v->valueint;
}

// The GDScript reference emits floating-point scores and reparses the
// serialized veto key. Preserve those JSON types in the raw CLI comparison.
Node real(int n) { return cJSON_CreateRaw((std::to_string(n)+".0").c_str()); }
Node key_copy(Node v) {
    if (cJSON_IsNumber(v)) return real(v->valueint);
    if (cJSON_IsString(v)) return text(v->valuestring);
    Node dst = cJSON_IsObject(v) ? record() : list();
    for (auto child = v->child; child; child = child->next) {
        if (cJSON_IsObject(v)) cJSON_AddItemToObject(dst,child->string,key_copy(child));
        else add(dst,key_copy(child));
    }
    return dst;
}

struct Writer {
    const Snapshot &s;
    Node plan(const Plan &p) const {
        auto a = move(s,p.action);
        if (p.promotion) {
            const char *names[] = {"queen","rook","bishop","knight"};
            for (int i = 0; i < 4; ++i)
                if (promotions[i] == p.promotion) cJSON_AddStringToObject(a,"promotion",names[i]);
        }
        if (p.grant) {
            const char *names[] = {"pawn","knight","bishop","rook"};
            for (int i = 0; i < 4; ++i)
                if (grant_options[i] == p.grant) cJSON_AddStringToObject(a,"grant",names[i]);
        }
        return a;
    }
    Node line(const Line &l) const {
        auto out = list();
        for (int i = 0; i < l.count; ++i) add(out,plan(l.moves[i]));
        return out;
    }
    Node row(const Row &r) const {
        const char *bounds[] = {"exact","upper","lower"};
        return record({{"action",plan(r.plan)},{"value",real(r.score)},{"bound",text(bounds[int(r.bound)])}});
    }
    Node rows(const std::vector<Row> &table) const {
        auto out = list();
        for (const auto &r : table) add(out,row(r));
        return out;
    }
    Node counts(const Counts &c) const {
        return record({{"nodes",number(c.nodes)},{"leaves",number(c.leaves)},
            {"cutoffs",number(c.cutoffs)},{"resolutions",number(c.resolutions)}});
    }

    Document write(const Search &r, bool tables) const {
        Document result(counts(r.counts),cJSON_Delete);
        auto dst = result.get();
        const char *statuses[] = {"completed","last_completed","unverified_fallback","all_refuted","partial_comparison"};
        const char *verification[] = {"none","won","rejected","retained_win","reply_win","strategy_win","tablebase","longest_defense"};
        if (r.defense_work) cJSON_AddNumberToObject(dst,"defense_work",r.defense_work);
        if (r.verification == Verification::longest_defense) {
            cJSON_AddNumberToObject(dst,"defeat_in",r.selected.count);
            cJSON_AddNumberToObject(dst,"force_size",r.force.size());
            cJSON_AddNumberToObject(dst,"delay_size",r.delay.size());
            if (tables) {
                auto force = cJSON_AddArrayToObject(dst,"force");
                for (int v : r.force) add(force,number(v));
                auto delay = cJSON_AddArrayToObject(dst,"delay");
                for (int v : r.delay) add(delay,number(v));
            }
        }
        if (r.strategy_work) cJSON_AddNumberToObject(dst,"strategy_work",r.strategy_work);
        if (!r.strategy.empty()) {
            cJSON_AddNumberToObject(dst,"strategy_size",r.strategy.size());
            if (tables) {
                auto tokens = cJSON_AddArrayToObject(dst,"strategy");
                for (int v : r.strategy) add(tokens,number(v));
            }
        }
        if (r.replay_work) cJSON_AddNumberToObject(dst,"replay_work",r.replay_work);
        if (!r.proof.empty()) {
            cJSON_AddNumberToObject(dst,"verified_replies",r.proof.size());
            if (tables) {
                auto proof = cJSON_AddArrayToObject(dst,"proof");
                for (const auto &w : r.proof)
                    add(proof,record({{"reply",move(s,w.defense)},
                                      {"finish",w.finish ? move(s,*w.finish) : cJSON_CreateNull()}}));
            }
        }
        cJSON_AddStringToObject(dst,"status",statuses[int(r.status)]);
        cJSON_AddStringToObject(dst,"stop",r.stop == Stop::work ? "work" :
            r.stop == Stop::clock ? "clock" : r.book ? "book" : r.estimate ? "target" : "");
        if (r.variation_work) {
            auto v = cJSON_AddObjectToObject(dst,"variation");
            cJSON_AddNumberToObject(v,"work",r.variation_work);
            cJSON_AddNumberToObject(v,"probes",r.variation_probes);
            cJSON_AddBoolToObject(v,"changed",r.varied);
            cJSON_AddBoolToObject(v,"limited",r.variation_limited);
        }
        if (r.estimate) cJSON_AddNumberToObject(dst,"estimated_work",r.estimate);
        cJSON_AddStringToObject(dst,"verification",verification[int(r.verification)]);
        if (r.verification == Verification::tablebase) {
            const auto answer = record({{"outcome",text(r.distance>0 ? "win" : r.distance<0 ? "loss" : "hold")},
                                        {"distance",number(std::abs(r.distance))},
                                        {"options",number(r.solution.size())}});
            if (tables) cJSON_AddItemToObject(answer,"routes",rows(r.solution));
            cJSON_AddItemToObject(dst,"tablebase",answer);
        }
        const int depth = r.iterations.size();
        cJSON_AddNumberToObject(dst,"depth",depth);
        cJSON_AddNumberToObject(dst,"attempted",r.tables.size());
        cJSON_AddItemToObject(dst,"line",line(r.selected));
        cJSON_AddItemToObject(dst,"value",r.scored ? real(r.selected.score) : cJSON_CreateNull());
        auto steps = cJSON_AddArrayToObject(dst,"iterations");
        for (int i = 0; i < depth; ++i) {
            const Iteration &it = r.iterations[i];
            auto item = counts(it.counts);
            cJSON_AddNumberToObject(item,"depth",i+1);
            cJSON_AddNumberToObject(item,"elapsed_us",it.elapsed_us);
            cJSON_AddItemToObject(item,"score",real(it.line.score));
            cJSON_AddItemToObject(item,"line",line(it.line));
            cJSON_AddNumberToObject(item,"witness_work",it.checks);
            cJSON_AddNumberToObject(item,"witness_wins",it.wins);
            cJSON_AddNumberToObject(item,"witness_skips",it.skipped);
            cJSON_AddNumberToObject(item,"hint_hits",0);
            cJSON_AddNumberToObject(item,"hint_promotions",0);
            add(steps,item);
        }
        auto sibling = cJSON_AddObjectToObject(dst,"sibling");
        const auto &h = r.replies;
        cJSON_AddNumberToObject(sibling,"probes",h.probes);
        cJSON_AddNumberToObject(sibling,"matches",h.matches);
        cJSON_AddNumberToObject(sibling,"early_cuts",h.early_cuts);
        // Successful hints need no full list, so no remainder is counted.
        cJSON_AddNumberToObject(sibling,"unranked_remainder",0);
        cJSON_AddNumberToObject(sibling,"generated",h.generated);
        cJSON_AddNumberToObject(sibling,"ranked",h.ranked);
        const auto &m = r.memo;
        cJSON_AddItemToObject(dst,"memo",record({{"probes",number(m.probes)},{"matches",number(m.matches)},
            {"exact",number(m.exact)},{"lower",number(m.lower)},{"upper",number(m.upper)},
            {"filled",number(m.filled)},{"replaced",number(m.replaced)},{"bytes",number(m.bytes)}}));
        auto scout = cJSON_AddObjectToObject(dst,"scout");
        cJSON_AddNumberToObject(scout,"probes",r.scouts);
        cJSON_AddNumberToObject(scout,"retries",r.retries);
        cJSON_AddNumberToObject(scout,"retry_work",r.retry_work);
        auto start = cJSON_AddArrayToObject(dst,"last_iteration_started");
        for (const auto &p : r.started) add(start,plan(p));
        auto vetoes = cJSON_AddArrayToObject(dst,"vetoes");
        for (const auto &v : r.vetoes) {
            Document key(plan(v.root),cJSON_Delete);
            add(vetoes,record({{"root",key_copy(key.get())},{"reply",plan(v.reply)}}));
        }
        cJSON_AddItemToObject(dst,"root_rows",depth ? rows(r.tables[depth-1]) : list());
        if (tables) {
            auto all = cJSON_AddArrayToObject(dst,"tables");
            for (const auto &table : r.tables) add(all,rows(table));
        }
        if (r.pair) {
            const Pair &p = *r.pair;
            cJSON_AddItemToObject(dst,"pair",record({{"depth",number(p.depth)},{"completed_roots",number(p.completed)},
                {"prior",row(p.prior)},{"alternative",row(p.alternative)}}));
        }
        auto assumptions = cJSON_AddObjectToObject(dst,"assumptions");
        auto decisions = cJSON_AddObjectToObject(assumptions,"choices");
        cJSON_AddObjectToObject(assumptions,"samples");
        for (int side : {0,1}) for (int kind : {0,1,2,3,4}) {
            if (!r.assumed[side][kind]) continue;
            std::string key = side ? "black/" : "white/";
            constexpr const char *names[] = {"promotion", "raise_dead", "movement_type_grant",
                                             "split", "engulf_release"};
            key += names[kind];
            cJSON_AddNumberToObject(decisions,key.c_str(),r.assumed[side][kind]);
        }
        cJSON_AddNumberToObject(dst,"policy_choices",r.policy_choices);
        cJSON_AddItemToObject(dst,"promotion_work",record({{"prompts",number(r.prompts)},
            {"choices",number(r.choices)},{"pruned",number(r.pruned)}}));
        if (r.grant_skips) cJSON_AddNumberToObject(dst,"grant_skips",r.grant_skips);
        if (r.grant_prompts)
            cJSON_AddItemToObject(dst,"grant_work",record({{"prompts",number(r.grant_prompts)},
                {"choices",number(r.grant_answers)},{"pruned",number(r.grant_pruned)}}));
        const auto &e = r.extension;
        cJSON_AddNumberToObject(dst,"skipped",e.skipped);
        cJSON_AddItemToObject(dst,"extension",record({{"tested",number(e.tested)},{"lists",number(e.lists)},
            {"resolutions",number(e.resolutions)},{"wins",number(e.wins)},{"nonwins",number(e.nonwins)},
            {"pending",number(e.pending)},{"sampled_prefix",number(0)},{"random",number(0)}}));
        return result;
    }
};
} // namespace

std::string think(const std::string &bytes, bool tables, Clock::time_point start,
                  const std::atomic<bool> *cancel, std::atomic<bool> *searched,
                  bool offline_wraith, bool retained_wins) noexcept try {
    const auto input = parse(bytes);
    const auto v = input.get();
    const auto exact = cJSON_GetObjectItemCaseSensitive(v,"exact");
    const auto target = cJSON_GetObjectItemCaseSensitive(v,"target");
    const auto pace = cJSON_GetObjectItemCaseSensitive(v,"pace_from");
    const auto opening = cJSON_GetObjectItemCaseSensitive(v,"opening");
    const auto tried = cJSON_GetObjectItemCaseSensitive(v,"tried");
    if (!cJSON_IsObject(v) || cJSON_GetArraySize(v) != 5 + (pace!=nullptr) +
            (exact!=nullptr) + (target!=nullptr) +
            (opening!=nullptr) + (tried!=nullptr) ||
        (exact && (!tables || !cJSON_IsBool(exact))) || !cJSON_IsBool(field(v,"witness")))
        throw std::invalid_argument("request");
    Limits limits;
    limits.offline_wraith = offline_wraith;
    limits.retained_wins = offline_wraith && retained_wins;
    limits.cancel = cancel;
    limits.searched = searched;
    limits.depth = limit(v,"depth",1,max_depth);
    limits.witness = cJSON_IsTrue(field(v,"witness"));
    limits.exact_roots = exact && cJSON_IsTrue(exact);
    limits.work = limit(v,"work",-1,1000000000);
    if (target) limits.target = limit(v,"target",0,1000000000);
    if (pace) {
        if (!limits.target) throw std::invalid_argument("missing work target");
        limits.pace_from = limit(v,"pace_from",5,limits.depth);
    }
    const int ms = limit(v,"ms",-1,3600000);
    if (ms >= 0) limits.deadline = start + std::chrono::milliseconds(ms);
    auto s = decode(field(v,"position"),false);
    if (opening) {
        const Action a = command(s,opening).action;
        if (exact || !limits.witness || !a.id || a.kind != Kind::move || a.via != absent || !legal(s.board,a))
            throw std::invalid_argument("opening");
        limits.opening = a;
    }
    if (tried) {
        if (exact || opening || !cJSON_IsArray(tried) || cJSON_GetArraySize(tried) < 1 ||
            cJSON_GetArraySize(tried) > int(limits.tried.size()) || s.board.mortar_count ||
            s.board.pursuit.count)
            throw std::invalid_argument("previous visits");
        const cJSON *item = nullptr;
        cJSON_ArrayForEach(item,tried) {
            const Action a = command(s,item).action;
            if (!a.id || a.side != s.board.actor || !legal(s.board,a))
                throw std::invalid_argument("previous action");
            limits.tried[limits.visits++] = a;
        }
    }
    // Preserve the exact name table and collision checks of shorter requests.
    // Include a potential terminal witness. Exhaustion still rejects a branch.
    const int horizon = limits.depth > 5 ? limits.depth : 5;
    const auto ids = reserve_ids(s,8*(horizon+1));
    const auto r = search(s.board,ids,limits);
    if (r.stop == Stop::unsupported || r.stop == Stop::cancelled || !r.selected.count ||
        !legal(s.board,r.selected.moves[0].action)) throw std::invalid_argument("no decision");
    return print(Writer{s}.write(r,tables));
} catch (...) {
    // Never pass exceptions or a partial score across the extension boundary.
    return R"({"status":"unsupported"})";
}
} // namespace dupre::wire
