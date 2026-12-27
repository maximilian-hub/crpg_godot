#pragma once
// The prediction is a move ordering hint. The opponent's full choice set,
// the rules engine and the independent win verifier stay the same.
#include "continuation.hpp"

namespace dupre::predicted {
using namespace wire;

inline Document ask(const cJSON *item, const std::string &mode) {
    auto s=decode(field(item,"position"),false);
    const auto ids=reserve_ids(s,96);
    const auto list=field(item,"forecast");
    const int n=cJSON_GetArraySize(list);
    if (!cJSON_IsArray(list) || n<1 || n>continuation::depth) throw std::invalid_argument("bad line");
    std::array<Action,continuation::depth> hints{};
    for (int i=0;i<n;++i) {
        hints[i]=command(s,cJSON_GetArrayItem(list,i)).action;
        if (!hints[i].id) throw std::invalid_argument("invalid forecast action");
    }
    if (!legal(s.board,hints[0])) throw std::invalid_argument("invalid first action");
    const int chosen=continuation::read_integer(field(item,"promotion"),0,4);
    const std::atomic<bool> cancel{mode=="cancel"};
    forcing::Limits limits{n,mode=="empty"?0:continuation::budget};
    if (mode=="deadline") limits.deadline=Clock::now();
    limits.cancel=&cancel;
    limits.wide=mode=="wide";
    limits.forecast=hints.data();
    limits.follow=mode!="first";
    limits.promote=chosen;
    auto r=forcing::prove(s.board,ids,limits);
    continuation::Cost cost{limits.deadline,&cancel};
    cost.work=r.work;
    if (r.verdict==forcing::Verdict::candidate) {
        continuation::Plan p;
        p.bound=n;
        p.route=std::move(r.tokens);
        if (continuation::prove(cost,s.board,ids,p) && p.primary==hints[0] &&
            p.choices.promotion.has_value()==(chosen!=0) &&
            (!chosen || *p.choices.promotion==promotions[chosen-1]))
            return continuation::describe(s,p,cost,nullptr);
    }
    constexpr const char *names[]{"not_executable","unknown","limit","interrupted","unsupported"};
    return Document(record({{"status",text("open")},{"reason",text(names[int(r.verdict)])},
                            {"work",number(cost.work)},{"audit",number(cost.audit)}}),cJSON_Delete);
}
}
