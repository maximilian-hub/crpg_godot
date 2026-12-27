// Exact, offline proposals. A successful answer for either player supplies
// an explicit strategy to the game. The verifier does not read our keys.
#include "strategy.hpp"
#include "search_json.hpp"
#include <iostream>
#include <iterator>
#include <unordered_map>

namespace {
using namespace dupre;
using namespace dupre::wire;
struct Unsupported {};
struct Limit {};

void check(bool condition) {
    if (!condition) throw Unsupported{};
}
int integer(const cJSON *v, int high) {
    check(cJSON_IsNumber(v) && v->valuedouble==v->valueint && v->valueint>=0 && v->valueint<=high);
    return v->valueint;
}

// Keys are scoped to one public root, objective and random stream. Only
// index completed primary states. Occupancy follows from ordered pieces.
// Keep every two-row record in full, including after a nonmoving ability.
std::string position(const Board &b, int left) {
    check(b.choice.kind==Prompt::none && !b.defeats && !b.queued && !b.passes && b.result==Result::ongoing);
    std::string key;
    key.reserve(43+16*b.count);
    auto byte = [&](auto v) { key += static_cast<char>(v); };
    auto id = [&](Id v) { byte(v); byte(v>>8); };
    auto wide = [&](std::uint32_t v) { id(v); id(v>>16); };
    auto piece = [&](const Piece &p) {
        id(p.id); byte(p.type); byte(p.side); byte(p.at);
        byte(p.max_hp); byte(p.hp); byte(p.power);
        byte(p.stun_timer); byte(p.cooldown); byte(p.scheduled);
        byte(p.moved | p.stunned<<1 | p.reset_pending<<2 | p.initial_pending<<3);
        byte(p.grant_count);
        for (int i=0;i<p.grant_count;++i) byte(p.grants[i]);
    };
    byte(left); byte(b.actor); byte(b.cooldowns_disabled);
    wide(b.turn); wide(b.next_id); wide(b.sequence);
    const auto &h = b.last;
    byte(memo::relevant(h));
    if (memo::relevant(h)) {
        id(h.id); byte(h.side); byte(h.type); byte(h.from); byte(h.to);
    }
    byte(b.count);
    for (int i=0;i<b.count;++i) piece(b.pieces[i]);
    for (const auto &v : b.stored) {
        byte(v.turns); byte(bool(v.piece.id));
        if (v.piece.id) piece(v.piece);
    }
    byte(b.mortar_count);
    for (int i=0;i<b.mortar_count;++i) {
        const auto &m = b.mortars[i];
        wide(m.landing); id(m.id); byte(m.anchor); byte(m.owner);
    }
    const auto &p = b.pursuit;
    for (Id x : p.sources) id(x);
    byte(p.count);
    for (int i=0;i<p.count;++i) {
        const auto &v = p.shots[i];
        wide(v.due); id(v.id); id(v.target); byte(v.at); byte(v.owner); byte(v.mortars_before);
    }
    if (p.present()) {
        for (int i=0;i<64;++i) if (p.marks[i]) {
            byte(i); id(p.marks[i]); byte((p.black_marks>>i)&1);
        }
    }
    return key;
}

struct Answer {
    bool won;
    int index;
    bool emitted = false;
};

struct Solver {
    Side target;
    IdSupply ids;
    int limit;
    std::unordered_map<std::string,Answer> cache{};
    std::array<std::optional<Action>,forcing::maximum+1> reply{};
    std::vector<int> tokens{};
    int work{},hits{},writes{},refs{},tests{};
    using Routes = std::vector<int>;

    Step step(const Board &b, const Actions &legal, int index) {
        if (work>=limit) throw Limit{};
        ++work;
        const auto result = b.choice.kind==Prompt::none ? detail::resolve_generated(b,legal[index],ids) :
                                            resolve(b,forcing::detail::select(b.choice,index),ids);
        check((result.status==Status::completed || result.status==Status::pending) && b.streams==result.state.streams);
        return result;
    }

    Routes order(const Board &b, int left, const Actions &legal) {
        Routes indices;
        if (b.choice.kind!=Prompt::none) {
            const int n = forcing::detail::options(b.choice);
            for (int i=0;i<n;++i) indices.push_back(i);
            return indices;
        }
        for (const auto &r : rank(b,legal)) indices.push_back(r.index);
        check(indices.size()==legal.size());
        if (reply[left]) {
            auto it=std::find_if(indices.begin(),indices.end(),[&](int i){return legal[i]==*reply[left];});
            if (it!=indices.end()) std::rotate(indices.begin(),it,it+1);
        }
        if (b.actor==target && left>=3) {
            Square enemy=absent;
            for (int i=0;i<b.count;++i) {
                const auto &p = b.pieces[i];
                if (p.side!=b.actor && king(p.type)) enemy=p.at;
            }
            check(enemy!=absent);
            std::stable_partition(indices.begin(),indices.end(),[&](int i) {
                const auto &a=legal[i];
                if (a.kind!=Kind::move) return false;
                auto p=*b.at(a.from);
                p.at=a.to;
                return attacks(b,p,enemy);
            });
        }
        const auto screen = threatened(b);
        if (screen.target)
            std::stable_partition(indices.begin(),indices.end(),[&](int i){return candidate(b,legal[i],screen);});
        return indices;
    }

    Answer search(const Board &b, int left, int commands) {
        const bool turn = b.choice.kind==Prompt::none;
        if (turn && (left==0 || b.result!=Result::ongoing)) return {won(b.result,target),-1};
        check(commands<128);
        const bool attacker = (turn ? b.actor : b.choice.owner)==target;
        if (turn && left==1 && attacker) {
            ++tests;
            // This saves proposal work only. A survival claim still has
            // to supply every legal last move and every choice to Godot.
            if (!threatened(b).target) return {false,-1};
        }
        std::string key;
        if (turn && left>=2) {
            key = position(b,left);
            auto old = cache.find(key);
            if (old!=cache.end()) { ++hits; return old->second; }
        }
        Actions legal;
        if (turn) generate(b,legal);
        const auto indices = order(b,left,legal);
        check(!indices.empty());
        Answer answer{!attacker,-1};
        for (int i:indices) {
            auto child = step(b,legal,i);
            if (search(child.state,left-int(turn),commands+1).won==attacker) {
                if (turn) reply[left]=legal[i];
                answer = {attacker,i};
                break;
            }
        }
        if (!key.empty()) {
            if (cache.size()>=900000) throw Limit{};
            check(cache.emplace(std::move(key),answer).second);
        }
        return answer;
    }

    void emit(const Board &b, int left, bool winning, int commands) {
        const bool turn = b.choice.kind==Prompt::none;
        if (turn && (!left || b.result!=Result::ongoing)) {
            check(won(b.result,target)==winning);
            return;
        }
        check(commands<128);
        if (tokens.size()>=8000000) throw Limit{};
        const bool chosen=((turn ? b.actor : b.choice.owner)==target)==winning;
        Answer *entry=nullptr;
        int index=-1;
        if (turn && left>=2) {
            auto it = cache.find(position(b,left));
            check(it!=cache.end() && it->second.won==winning);
            entry=&it->second;
            if (entry->emitted) {
                tokens.push_back(0);
                ++refs;
                return;
            }
            index=entry->index;
        } else if (chosen) {
            auto a=search(b,left,commands);
            check(a.won==winning);
            index=a.index;
        }
        Actions legal;
        if (turn) generate(b,legal);
        int n=turn ? int(legal.size()) : forcing::detail::options(b.choice);
        check(n>0 && index<n && (index>=0)==chosen);
        tokens.push_back(chosen ? index+1 : -n);
        for (int i=chosen ? index : 0;i<(chosen ? index+1 : n);++i) {
            const auto child = step(b,legal,i);
            ++writes;
            emit(child.state,left-int(turn),winning,commands+1);
        }
        if (entry) entry->emitted=true;
    }
};

Document propose(const cJSON *item) {
    auto s=decode(field(item,"position"),false);
    auto side=field(item,"side");
    check(cJSON_IsString(side) && cJSON_IsTrue(field(item,"win")) && cJSON_GetArraySize(item)==5);
    std::string goal=side->valuestring;
    check(goal=="black" || goal=="white");
    const int depth=integer(field(item,"depth"),forcing::maximum);
    Solver sol{goal=="white" ? Side::white : Side::black,reserve_ids(s,8*(depth+1)),
               integer(field(item,"limit"),100000000)};
    const char *status;
    int cost=0;
    try {
        check(s.board.choice.kind==Prompt::none && s.board.result==Result::ongoing);
        const bool winning=sol.search(s.board,depth,0).won;
        cost=sol.work;
        sol.emit(s.board,depth,winning,0);
        status=winning ? "won" : "survives";
    } catch (Limit &) {
        status="limit";
        sol.tokens.clear();
    } catch (Unsupported &) {
        status="unsupported";
        sol.tokens.clear();
    }
    auto route=list();
    for (int v:sol.tokens) add(route,number(v));
    return Document(record({{"status",text(status)},{"tokens",route},{"work",number(sol.work)},
        {"search",number(cost)},{"entries",number(sol.cache.size())},{"hits",number(sol.hits)},
        {"tests",number(sol.tests)},{"commands",number(sol.writes)},{"references",number(sol.refs)}}),cJSON_Delete);
}
}

int main() try {
    const auto data = parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    check(cJSON_IsArray(data.get()));
    const cJSON *q;
    int i=0;
    std::cout << '[';
    cJSON_ArrayForEach(q,data.get()) {
        if (i++) std::cout << ',';
        std::cout << print(propose(q));
    }
    std::cout << "]\n";
} catch (...) {
    std::cerr << "Invalid decision proof request\n";
    return 1;
}
