#pragma once
// Fixed first move. The rest of a predicted attack is advice for ordering,
// never a restriction on the opposing player's legal actions or choices.
#include "continuation.hpp"

namespace dupre::continuation {
constexpr int direct_budget=16384;

inline std::optional<Plan> confirm(Cost &cost,const Board &b,const IdSupply &ids,
                                   const Line &line,int allowance=budget) {
    if (line.count<1 || line.count>depth || line.score!=victory-line.count ||
        !legal(b,line.moves[0].action) || allowance<1 || allowance>budget) return {};
    std::array<Action,depth> path{};
    for (int i=0;i<line.count;++i) path[i]=line.moves[i].action;
    const auto &requested=line.moves[0];
    if (requested.grant && requested.promotion) return {};
    forcing::Limits limits{line.count,0,cost.deadline,cost.cancel};
    limits.forecast=path.data();
    limits.choices=line.moves.data();
    if (requested.promotion) {
        auto it=std::find(promotions.begin(),promotions.end(),*requested.promotion);
        if (it==promotions.end()) return {};
        limits.promote=int(it-promotions.begin())+1;
    }
    for (bool wide : {false,true}) {
        cost.poll();
        limits.wide=limits.follow=wide;
        limits.work=(wide ? allowance : std::min(allowance,direct_budget))-cost.work;
        if (limits.work<=0) break;
        auto r=forcing::prove(b,ids,limits);
        cost.work+=r.work;
        if (r.verdict==forcing::Verdict::interrupted || r.verdict==forcing::Verdict::unsupported)
            return {};
        if (r.verdict!=forcing::Verdict::candidate) continue;
        Plan plan;
        plan.bound=line.count;
        plan.route=std::move(r.tokens);
        if (prove(cost,b,ids,plan) && plan.primary==requested.action &&
            plan.choices.promotion==requested.promotion && plan.choices.grant==requested.grant)
            return plan;
        return {};
    }
    return {};
}
}

namespace dupre::predicted {
using namespace wire;

inline Document ask(const cJSON *item,const std::string &mode) {
    auto s=decode(field(item,"position"),false);
    const auto ids=reserve_ids(s,96);
    auto list=field(item,"forecast");
    auto movement=field(item,"movements");
    Line l{};
    l.count=cJSON_GetArraySize(list);
    if (!cJSON_IsArray(list) || l.count<1 || l.count>continuation::depth ||
        !cJSON_IsArray(movement) || cJSON_GetArraySize(movement)!=l.count)
        throw std::invalid_argument("bad line");
    l.score=victory-l.count;
    for (int i=0;i<l.count;++i) {
        const auto node=cJSON_GetArrayItem(list,i);
        auto &p=l.moves[i];
        p.action=command(s,node).action;
        if (!p.action.id) throw std::invalid_argument("invalid forecast action");
        int selected=continuation::read_integer(cJSON_GetArrayItem(movement,i),0,4);
        if (selected) p.grant=grant_options[selected-1];
    }
    int selected=continuation::read_integer(field(item,"promotion"),0,4);
    if (selected) l.moves[0].promotion=promotions[selected-1];
    const std::atomic<bool> cancel{mode=="cancel"};
    continuation::Cost cost{mode=="deadline"?Clock::now():Clock::time_point::max(),&cancel};
    try {
        auto plan=continuation::confirm(cost,s.board,ids,l,mode=="empty"?0:continuation::budget);
        if (plan) return continuation::describe(s,*plan,cost,nullptr);
    } catch (const continuation::Halt &) {}
    return Document(record({{"status",text("open")},{"work",number(cost.work)},
                            {"audit",number(cost.audit)}}),cJSON_Delete);
}
}
