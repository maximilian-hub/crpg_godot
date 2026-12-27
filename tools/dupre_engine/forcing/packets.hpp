#pragma once

// Group only identical proofs with the same remaining deadline. A diagram
// identifies candidates. It never determines their legality or their value.
#include "search_json.hpp"
#include <algorithm>
#include <cstring>
#include <map>
#include <set>
#include <vector>

namespace dupre::packets {
constexpr std::size_t branches = 2048;
struct Group {
    int left;
    std::size_t begin, end;
    std::set<std::string> keys;
};

template<class Plan>
bool group(Plan &plan, std::size_t limit) {
    using Label = std::pair<int,std::vector<int>>;
    std::map<Label,std::size_t> index;
    for (const auto &part:plan.replies) {
        const int left=plan.latest-part.ply;
        if (left<=0 || part.begin>=part.end || part.end>plan.route.size()) return false;
        auto first=plan.route.begin()+part.begin;
        Label key{left,std::vector<int>(first,plan.route.begin()+part.end)};
        auto slot=index.emplace(std::move(key),plan.groups.size());
        if (slot.second) {
            if (plan.groups.size()>=limit) return false;
            plan.groups.push_back(Group{left,part.begin,part.end,{}});
        }
        plan.groups[slot.first->second].keys.insert(part.diagram);
    }
    return true;
}

inline wire::Node diagrams(const Group &group) {
    if (group.keys.size()==1) return wire::text(group.keys.begin()->c_str());
    auto values=wire::list();
    for (const auto &key:group.keys) wire::add(values,wire::text(key.c_str()));
    return values;
}

inline bool valid(const cJSON *v, char side) {
    if (!cJSON_IsString(v) || std::strlen(v->valuestring)!=65 || v->valuestring[0]!=side) return false;
    return std::all_of(v->valuestring+1,v->valuestring+65,[](char c){
        return c=='0' || (c>='A' && c<='O') || (c>='a' && c<='o');
    });
}

// Read the whole envelope, including unused records, before trying a match.
// Reject unordered or duplicate keys and keep both count limits.
inline bool inspect(const cJSON *keys, const std::string &here, std::size_t &seen, bool &match) {
    if (cJSON_IsString(keys)) {
        if (++seen>branches || !valid(keys,here.front())) return false;
        match=here==keys->valuestring;
        return true;
    }
    if (!cJSON_IsArray(keys) || !keys->child || !keys->child->next) return false;
    const char *last=nullptr;
    const cJSON *v=nullptr;
    cJSON_ArrayForEach(v,keys) {
        if (++seen>branches || !valid(v,here.front()) || (last && std::strcmp(last,v->valuestring)>=0))
            return false;
        if (here==v->valuestring) match=true;
        last=v->valuestring;
    }
    return true;
}
}
