#pragma once

// Optional proof search for the experimental controller. Lines from a
// previous ticket are untrusted hints, never cached moves or scores.
#include "strategy.hpp"
#include "search.hpp"
#include "search_json.hpp"

namespace dupre::continuation {
using namespace wire;
constexpr int depth = 11, budget = 63488, max_routes = 256;
constexpr auto window = std::chrono::milliseconds(250);
constexpr auto margin = std::chrono::milliseconds(10);
constexpr int amounts[]{512,1536,4096,16384,40960};

struct Halt {};
struct Rejected {};
struct Cost {
    Clock::time_point deadline{};
    const std::atomic<bool> *cancel{};
    int work{}, audit{};
    void poll() const {
        if ((cancel && cancel->load(std::memory_order_relaxed)) ||
            (deadline!=Clock::time_point::max() && Clock::now()>=deadline)) throw Halt{};
    }
};

// This index ignores cooldowns, IDs and health on purpose. Two identical
// diagrams can have different legal moves and different outcomes. The entire
// proof is checked again, including every defense, on the NEW state.
inline std::string diagram(const Board &b) {
    std::string key(65,'0');
    key[0] = b.actor==Side::white ? 'w' : 'b';
    for (int i=0;i<b.count;++i) {
        const auto &p=b.pieces[i];
        key[p.at+1] = char((p.side==Side::white ? 'A' : 'a')+int(p.type));
    }
    return key;
}

struct Part {
    std::string diagram;
    int ply;
    std::size_t begin,end;
};
struct Plan {
    std::vector<int> route{};
    int bound{}, latest{};
    std::vector<Part> replies{};
    Action primary{};
    bool saved{};
};

struct Check {
    Cost &cost;
    const Board &root;
    const IdSupply &ids;
    Plan &plan;
    std::size_t cursor{};

    bool visit(const Board &b, int ply, int commands, bool inside=false) {
        const auto &c = b.choice;
        bool turn = c.kind==Prompt::none;
        if (b.streams!=root.streams) return false;
        if (turn && b.result!=Result::ongoing) {
            plan.latest = std::max(plan.latest,ply);
            return won(b.result,root.actor);
        }
        if ((turn && ply>=plan.bound) || commands>=128 || cursor>=plan.route.size()) return false;
        bool choose = (turn ? b.actor : c.owner)==root.actor;
        if (choose && !turn) return false;
        bool save = choose && ply && !inside;
        const auto begin = cursor;
        const int token = plan.route[cursor++];
        Actions actions;
        if (turn) generate(b,actions);
        const int n = turn ? int(actions.size()) : forcing::detail::options(c);
        if (n<=0 || (choose ? token<1 || token>n : token!=-n)) return false;
        for (int i=choose ? token-1 : 0;i<(choose ? token : n);++i) {
            if (cost.audit>=budget) throw Halt{};
            if (!(cost.audit++ % 16)) cost.poll();
            Command cmd{};
            if (turn) {
                cmd.action = actions[i];
                if (!ply) plan.primary=cmd.action;
            } else cmd = forcing::detail::select(c,i);
            const auto child=resolve(b,cmd,ids);
            if ((child.status!=Status::completed && child.status!=Status::pending) ||
                !visit(child.state,ply+int(turn),commands+1,inside || save)) return false;
        }
        if (save) {
            if (plan.replies.size()>=max_routes) return false;
            plan.replies.push_back({diagram(b),ply,begin,cursor});
        }
        return true;
    }
};

inline bool prove(Cost &cost, const Board &b, const IdSupply &ids, Plan &p) {
    cost.poll();
    Check verifier{cost,b,ids,p};
    const bool ok = b.result==Result::ongoing && b.choice.kind==Prompt::none &&
                    verifier.visit(b,0,0) && verifier.cursor==p.route.size() && p.latest &&
                    p.latest<=p.bound && legal(b,p.primary);
    cost.poll();
    return ok;
}

inline int read_integer(const cJSON *v,int lo,int hi) {
    if (!cJSON_IsNumber(v) || v->valuedouble!=v->valueint ||
        v->valueint<lo || v->valueint>hi) throw Rejected{};
    return v->valueint;
}

inline std::optional<Plan> resume(Cost &cost,const Board &b,const IdSupply &ids,const cJSON *hints) {
    if (!cJSON_IsArray(hints) || cJSON_GetArraySize(hints)>max_routes) return {};
    const auto here=diagram(b);
    int count=0;
    const cJSON *v=nullptr;
    cJSON_ArrayForEach(v,hints) {
        cost.poll();
        if (!cJSON_IsObject(v) || cJSON_GetArraySize(v)!=3) return {};
        auto key=cJSON_GetObjectItemCaseSensitive(v,"board");
        if (!cJSON_IsString(key)) return {};
        auto route=cJSON_GetObjectItemCaseSensitive(v,"route");
        if (!cJSON_IsArray(route)) return {};
        int n=cJSON_GetArraySize(route);
        if (n<1 || n>budget-count) return {};
        count+=n;
        if (here!=key->valuestring) continue;
        Plan p;
        p.bound=read_integer(cJSON_GetObjectItemCaseSensitive(v,"left"),1,depth-1);
        p.saved=true;
        p.route.reserve(n);
        const cJSON *a=nullptr;
        cJSON_ArrayForEach(a,route) p.route.push_back(read_integer(a,-budget,budget));
        if (prove(cost,b,ids,p)) return p;
    }
    return {};
}

inline std::optional<Plan> discover(Cost &cost,const Board &b,const IdSupply &ids) {
    int limit=1;
    for (int amount:amounts) {
        cost.poll();
        limit+=2;
        const auto stop=cost.deadline;
        auto result=forcing::prove(b,ids,{limit,amount,stop,cost.cancel});
        cost.work+=result.work;
        if (result.verdict==forcing::Verdict::candidate) {
            Plan plan;
            plan.route=std::move(result.tokens);
            plan.bound=limit;
            if (prove(cost,b,ids,plan)) return plan;
            return {};
        }
        if (!result.work || (result.verdict!=forcing::Verdict::limit &&
            result.verdict!=forcing::Verdict::unknown)) break;
    }
    return {};
}

inline Document describe(const Snapshot &s,const Plan &p,const Cost &cost,const Search *base) {
    Document result(record({{"status",text("completed")},{"stop",text(p.saved ? "continue_win" : "extended_win")},
        {"verification",text("extended_win")},{"value",number(victory-p.latest)},{"depth",number(0)},
        {"resolutions",number(cost.work+cost.audit+(base ? base->counts.resolutions : 0))},
        {"iterations",list()}}),cJSON_Delete);
    auto dst=result.get();
    add(cJSON_AddArrayToObject(dst,"line"),move(s,p.primary));
    auto proof=cJSON_AddObjectToObject(dst,"extension_win");
    cJSON_AddNumberToObject(proof,"latest",p.latest);
    cJSON_AddNumberToObject(proof,"depth",p.bound);
    cJSON_AddNumberToObject(proof,"search",cost.work);
    cJSON_AddNumberToObject(proof,"audit",cost.audit);
    auto tokens=cJSON_AddArrayToObject(proof,"tokens");
    for (int v:p.route) add(tokens,number(v));
    auto hints=cJSON_AddArrayToObject(proof,"continuations");
    for (const auto &part:p.replies) {
        auto item=record({{"board",text(part.diagram.c_str())},{"left",number(p.latest-part.ply)}});
        auto route=cJSON_AddArrayToObject(item,"route");
        for (std::size_t k=part.begin;k<part.end;++k) add(route,number(p.route[k]));
        add(hints,item);
    }
    if (base) cJSON_AddItemToObject(proof,"ordinary",record({
        {"depth",number(base->iterations.size())},{"work",number(base->counts.resolutions)},
        {"first",move(s,base->selected.moves[0].action)},{"value",number(base->selected.score)}}));
    return result;
}

// First try a prior plan after a real submission. A miss receives the
// standard search with its original absolute deadline. A new attack uses
// spare time only after the standard player has finished its comparison.
inline std::optional<std::string> attempt(const Snapshot &s, const IdSupply &ids,
                                         const Limits &limits, const Search *base, const cJSON *hints) try {
    auto now=Clock::now();
    if (!limits.witness || !limits.target || limits.exact_roots || limits.work!=-1 ||
        limits.deadline==Clock::time_point::max() || limits.deadline-now<window+margin ||
        limits.opening || limits.depth<7) return {};
    if (base && (hints || base->book || base->verification!=Verification::none ||
                 base->stop!=Stop::none || !base->selected.count || !base->scored)) return {};
    if (!base && !hints) return {};
    Cost cost{now+window,limits.cancel};
    auto p=base ? discover(cost,s.board,ids) : resume(cost,s.board,ids,hints);
    if (!p) return {};
    auto bytes=print(describe(s,*p,cost,base));
    cost.poll();
    if (limits.searched) limits.searched->store(true,std::memory_order_relaxed);
    return bytes;
} catch (const Halt &) {
    return {};
} catch (const Rejected &) {
    return {};
}
}
