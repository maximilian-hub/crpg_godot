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
        const char *verification[] = {"none","won","rejected"};
        cJSON_AddStringToObject(dst,"status",statuses[int(r.status)]);
        cJSON_AddStringToObject(dst,"stop",r.stop == Stop::work ? "work" : r.stop == Stop::clock ? "clock" : "");
        cJSON_AddStringToObject(dst,"verification",verification[int(r.verification)]);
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
            cJSON_AddNumberToObject(item,"hint_hits",0);
            cJSON_AddNumberToObject(item,"hint_promotions",0);
            add(steps,item);
        }
        auto sibling = cJSON_AddObjectToObject(dst,"sibling");
        for (auto k : {"probes","matches","early_cuts","unranked_remainder","generated","ranked"})
            cJSON_AddNumberToObject(sibling,k,0); // disabled in the reference arm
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
        for (int side : {0,1}) for (int kind : {0,1}) {
            if (!r.assumed[side][kind]) continue;
            std::string key = side ? "black/" : "white/";
            key += kind ? "raise_dead" : "promotion";
            cJSON_AddNumberToObject(decisions,key.c_str(),r.assumed[side][kind]);
        }
        cJSON_AddNumberToObject(dst,"policy_choices",r.policy_choices);
        cJSON_AddItemToObject(dst,"promotion_work",record({{"prompts",number(r.prompts)},
            {"choices",number(r.choices)},{"pruned",number(r.pruned)}}));
        const auto &e = r.extension;
        cJSON_AddNumberToObject(dst,"skipped",e.skipped);
        cJSON_AddItemToObject(dst,"extension",record({{"tested",number(e.tested)},{"lists",number(e.lists)},
            {"resolutions",number(e.resolutions)},{"wins",number(e.wins)},{"nonwins",number(e.nonwins)},
            {"pending",number(e.pending)},{"sampled_prefix",number(0)},{"random",number(0)}}));
        return result;
    }
};
} // namespace

std::string think(const std::string &bytes, bool tables) noexcept try {
    const auto start = Clock::now();
    const auto input = parse(bytes);
    const auto v = input.get();
    if (!cJSON_IsObject(v) || cJSON_GetArraySize(v) != 4) throw std::invalid_argument("request");
    Limits limits;
    limits.depth = limit(v,"depth",1,3);
    limits.work = limit(v,"work",-1,1000000000);
    const int ms = limit(v,"ms",-1,3600000);
    if (ms >= 0) limits.deadline = start + std::chrono::milliseconds(ms);
    auto s = decode(field(v,"position"),false);
    const auto ids = reserve_ids(s,32);
    const auto r = search(s.board,ids,limits);
    if (r.stop == Stop::unsupported || r.stop == Stop::cancelled || !r.selected.count ||
        !legal(s.board,r.selected.moves[0].action)) throw std::invalid_argument("no decision");
    return print(Writer{s}.write(r,tables));
} catch (...) {
    // Never pass exceptions or a partial score across the extension boundary.
    return R"({"status":"unsupported"})";
}
} // namespace dupre::wire
