#pragma once
// Same categories as the offline branch solver. The legal list and
// filtering belong to the certificate search. Change only their order.
#include "judgment.hpp"
#include <algorithm>
#include <optional>
#include <vector>

namespace dupre::ordered {

template<class Visit>
void prioritize(const Board &b,const Actions &legal,std::vector<Visit> &visits,
                bool attacker,int left,const std::optional<Action> &reply,
                const WinScreen &screen,const Piece &enemy) {
    std::vector<int> priority(legal.size());
    const int stride=int(legal.size())+1;
    int order=stride;
    for (const auto &item : rank(b,legal)) {
        const auto &a=legal[item.index];
        int value=--order;
        if (reply && *reply==a) value+=stride;
        if (attacker && left>=3 && a.kind==Kind::move) {
            auto p=*b.at(a.from);
            p.at=a.to;
            if (attacks(b,p,enemy.at)) value+=2*stride;
        }
        if (screen.target && candidate(b,a,screen)) value+=4*stride;
        priority[item.index]=value;
    }
    for (auto &v:visits) v.priority=priority[v.index];
}

}
