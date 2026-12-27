#pragma once

// Lab only. A winning primary and its first response travel as one proposal.
// No search caches, scores or prior moves are shared with ordinary play.
#include "search.hpp"
#include "search_json.hpp"
#include "strategy.hpp"

namespace dupre::conditional {
using namespace wire;
constexpr int horizon = 3, budget = 4096, minimum_ms = 200;
constexpr auto allowance = std::chrono::microseconds(50000);

struct Answer {
    Square prior, target;
    std::vector<Square> options;
};

struct Attempt {
    forcing::Result proof{};
    int replay{}, latest{};
    Action primary{};
    std::vector<Answer> answers{};
    const char *status = "skip";
    bool ready() const { return proof.verdict==forcing::Verdict::candidate && !answers.empty(); }
};

inline bool eligible(const Board &b) {
    if (b.choice.kind!=Prompt::none || b.result!=Result::ongoing || b.mortar_count ||
        b.pursuit.present() || threatened(b).target) return false;
    bool owner = false, victim = false;
    for (int i=0;i<b.count;++i) {
        const auto &p = b.pieces[i];
        if (p.side==b.actor) owner |= p.type==Type::necromancer;
        else victim |= forcing::can_raise(p.type);
    }
    return owner && victim;
}

// Interpret the proposed certificate independently in generator order. Only
// the first decision can change our prompt policy. The defender is unrestricted.
// If any reply would require a plan we cannot deliver, drop the entire attempt.
struct Verify {
    const Board &start;
    const IdSupply &ids;
    const forcing::Limits &limits;
    Attempt &out;
    std::size_t cursor{};

    void poll() const {
        if ((limits.cancel && limits.cancel->load(std::memory_order_relaxed)) ||
            Clock::now()>=limits.deadline) throw forcing::Verdict::interrupted;
    }
    bool visit(const Board &b, int ply, Square prior=absent, bool answered=false) {
        if (b.streams!=start.streams) return false;
        const auto &c = b.choice;
        const bool turn = c.kind==Prompt::none;
        if (turn && ply && !answered) return false;
        if (turn && b.result!=Result::ongoing) {
            out.latest = std::max(out.latest,ply);
            return won(b.result,start.actor);
        }
        if (cursor>=out.proof.tokens.size()) return false;
        const int token = out.proof.tokens[cursor++];
        const bool pick = (turn ? b.actor : c.owner)==start.actor;
        Actions actions;
        if (turn) {
            if (ply>=horizon || pick!=(ply!=1)) return false;
            generate(b,actions);
        } else if (ply==1 && (c.kind!=Prompt::raise_dead || answered || (!pick && prior!=absent))) {
            return false;
        }
        const int n = turn ? int(actions.size()) : forcing::detail::options(c);
        if (n<1 || (pick ? (token<1 || token>n) : token!=-n)) return false;
        for (int i=pick ? token-1 : 0;i<(pick ? token : n);++i) {
            if (out.replay>=out.proof.work) return false;
            if (!(out.replay++ % 16)) poll();
            Command cmd{};
            Square before = prior;
            bool sent = answered;
            if (turn) {
                cmd.action = actions[i];
                if (ply==0) {
                    const auto *v = b.at(cmd.action.to);
                    if (cmd.action.kind!=Kind::move || cmd.action.via!=absent ||
                        !v || v->side==b.actor || !forcing::can_raise(v->type)) return false;
                    out.primary = cmd.action;
                }
            } else {
                cmd = forcing::detail::select(c,i);
                if (pick) {
                    if (c.kind!=Prompt::raise_dead) return false;
                    if (ply==1) {
                        out.answers.push_back({prior,cmd.target,{c.targets.begin(),c.targets.begin()+n}});
                        sent = true;
                    }
                    if ((ply!=1 || limits.ordinary) && policy(b).target!=cmd.target) return false;
                } else if (ply==1) before = cmd.target;
            }
            const auto step = resolve(b,cmd,ids);
            if ((step.status!=Status::pending && step.status!=Status::completed) ||
                !visit(step.state,ply+int(turn),before,sent)) return false;
        }
        return true;
    }
};

inline Attempt try_plan(const Board &root, const IdSupply &ids, forcing::Limits limits) {
    Attempt out;
    if (!eligible(root)) return out;
    out.proof = forcing::prove(root,ids,limits);
    auto &r = out.proof;
    using V = forcing::Verdict;
    if (r.verdict==V::candidate) {
        try {
            Verify audit{root,ids,limits,out};
            if (!audit.visit(root,0) || audit.cursor!=r.tokens.size() || out.answers.empty())
                throw V::unsupported;
            audit.poll();
        } catch (V v) {
            r.verdict = v;
            r.tokens.clear();
            out.answers.clear();
        }
    }
    out.status = r.verdict==V::candidate ? "candidate" : r.verdict==V::limit ? "limit" :
                 r.verdict==V::unknown ? "unknown" : r.verdict==V::interrupted ? "interrupted" : "unsupported";
    return out;
}

inline Node point(Square sq) {
    if (sq==absent) return cJSON_CreateNull();
    auto v = list();
    add(v,number(row(sq)));
    add(v,number(col(sq)));
    return v;
}

inline Document encode(const Snapshot &s, const Attempt &a) {
    const auto &r = a.proof;
    auto detail = record({{"status",text(a.status)},{"work",number(r.work)},{"replay",number(a.replay)},
                          {"nodes",number(r.nodes)},{"prompts",number(r.prompts)}});
    Document doc(record({{"attack",detail}}),cJSON_Delete);
    if (!a.ready()) return doc;
    auto answers = cJSON_AddArrayToObject(detail,"answers");
    for (const auto &p : a.answers) {
        auto options = list();
        for (auto sq : p.options) add(options,point(sq));
        add(answers,record({{"prior",point(p.prior)},{"target",point(p.target)},{"options",options}}));
    }
    auto tokens = cJSON_AddArrayToObject(detail,"tokens");
    for (int n : r.tokens) add(tokens,number(n));
    cJSON_AddNumberToObject(detail,"latest",a.latest);
    auto d = doc.get();
    cJSON_AddStringToObject(d,"status","completed");
    cJSON_AddStringToObject(d,"stop","conditional_win");
    cJSON_AddStringToObject(d,"verification","conditional_win");
    cJSON_AddNumberToObject(d,"value",victory-a.latest);
    cJSON_AddNumberToObject(d,"depth",0);
    cJSON_AddNumberToObject(d,"resolutions",r.work+a.replay);
    cJSON_AddArrayToObject(d,"iterations");
    add(cJSON_AddArrayToObject(d,"line"),move(s,a.primary));
    return doc;
}

inline std::optional<std::string> offer(const Snapshot &s, const IdSupply &ids, const Limits &limits, int ms) {
    if (ms<minimum_ms || limits.work!=-1 || limits.depth<horizon || limits.opening ||
        limits.exact_roots || !limits.witness || !limits.target) return {};
    const auto stop = std::min(limits.deadline,Clock::now()+allowance);
    auto a = try_plan(s.board,ids,{horizon,budget,stop,limits.cancel});
    if (!a.ready()) return {};
    auto json = print(encode(s,a));
    if (Clock::now()>=stop || (limits.cancel && limits.cancel->load(std::memory_order_relaxed))) return {};
    if (limits.searched) limits.searched->store(true,std::memory_order_relaxed);
    return json;
}
} // namespace dupre::conditional
