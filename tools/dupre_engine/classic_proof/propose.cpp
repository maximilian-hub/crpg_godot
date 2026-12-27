// Offline Classic strategies. The independent game referee checks the entire
// claim, including whether a proposed transposition really is interchangeable.
#include "judgment.hpp"
#include "search_json.hpp"
#include <algorithm>
#include <array>
#include <iostream>
#include <iterator>
#include <optional>
#include <string>
#include <unordered_map>

namespace {
using namespace dupre;
using namespace dupre::wire;
constexpr int max_depth = 24;
constexpr int safe_leaf = -1000000;
struct Unsupported {};
struct Limit {};

void ensure(bool condition) {
    if (!condition) throw Unsupported{};
}
int integer(const cJSON *v, int upper) {
    ensure(cJSON_IsNumber(v) && v->valueint >= 0 && v->valueint <= upper && v->valuedouble == v->valueint);
    return v->valueint;
}

void eligible(const Board &b) {
    ensure(b.count >= 2 && b.count <= 12 && b.result == Result::ongoing &&
           b.choice.kind == Prompt::none && !b.defeats && !b.queued && !b.passes &&
           !b.mortar_count && !b.pursuit.count && !b.pursuit.present() &&
           !b.stored[0].piece.id && !b.stored[1].piece.id);
    std::array<int,2> kings{};
    std::optional<Side> pawns;
    for (int i = 0; i < b.count; ++i) {
        const auto &p = b.pieces[i];
        ensure(p.hp == 1 && p.max_hp == 1 && p.power == 1 && !p.grant_count &&
               !p.stunned && !p.stun_timer && !p.scheduled && !p.cooldown &&
               !p.initial_pending && !p.reset_pending && p.at < 64 && b.at(p.at) == &p);
        switch (p.type) {
            case Type::classic:
                ensure(p.moved);
                kings[static_cast<int>(p.side)]++;
                break;
            case Type::pawn:
                ensure(!pawns || *pawns == p.side);
                pawns = p.side;
                break;
            case Type::rook: case Type::bishop: case Type::knight: case Type::queen: break;
            default: throw Unsupported{};
        }
    }
    ensure(kings[0] == 1 && kings[1] == 1);
}

// The table belongs to a single question. All effects are excluded at entry.
// There can never be an enemy pawn for en passant. Keep ordered identities
// and every moved flag, even for pieces whose moves are unconditional.
std::string key(const Board &b, int left) {
    std::string s;
    s.reserve(14 + 5*b.count);
    auto append = [&](std::uint32_t value, int size) {
        for (int k = 0; k < size; ++k) s += static_cast<char>((value >> (8*k)) & 255);
    };
    append(left,1);
    append(static_cast<unsigned>(b.actor),1);
    append(b.turn,4);
    append(b.next_id,4);
    append(b.sequence,4);
    for (int i = 0; i < b.count; ++i) {
        const auto &p = b.pieces[i];
        append(p.id,2);
        append(p.at,1);
        append(static_cast<unsigned>(p.type),1);
        append(static_cast<unsigned>(p.side) + 2*int(p.moved),1);
    }
    return s;
}

bool targetable(const Board &b) {
    Square k = absent;
    for (int i = 0; i < b.count; ++i) {
        auto &p = b.pieces[i];
        if (p.type == Type::classic && p.side != b.actor) k = p.at;
    }
    ensure(k < absent);
    for (int i = 0; i < b.count; ++i) {
        const auto &p = b.pieces[i];
        if (p.side == b.actor && attacks(b,p,k)) return true;
    }
    return false;
}

struct Answer {
    bool wins;
    int selected; // A legal option for the decision owner, or -1 for all.
    bool emitted = false;
};

struct Trial {
    IdSupply ids;
    Side target;
    int limit;
    std::array<std::optional<Action>,max_depth+1> last{};
    std::unordered_map<std::string, Answer> table{};
    std::vector<int> tokens{};
    int work{}, hits{}, writes{}, attempts{}, references{}, safe{};

    void put(int token) {
        if (tokens.size() >= 8000000) throw Limit{};
        tokens.push_back(token);
    }
    Step step(const Board &b, const Actions &moves, int i) {
        if (work >= limit) throw Limit{};
        ++work;
        auto next = [&]() {
            if (b.choice.kind == Prompt::none) return detail::resolve_generated(b,moves.at(i),ids);
            ensure(b.choice.kind == Prompt::promotion);
            Command cmd{};
            cmd.answer = Prompt::promotion;
            cmd.selection = promotions.at(i);
            return resolve(b,cmd,ids);
        }();
        ensure((next.status == Status::completed || next.status == Status::pending) &&
               b.streams == next.state.streams);
        return next;
    }

    // Every published choice is tested to a terminal or to the exact
    // deadline. Ranking only affects which choice to try first.
    Answer search(const Board &b, int left) {
        const bool primary = b.choice.kind == Prompt::none;
        if (primary && (b.result != Result::ongoing || left == 0)) return {won(b.result,target),-1};
        const bool actor = (primary ? b.actor : b.choice.owner) == target;
        if (primary && actor && left == 1) {
            ++attempts;
            // No effect in this slice can end the game away from contact.
            // A proposal here still requires Godot to generate all options.
            if (!targetable(b)) return {false,-1};
        }
        const bool cache = primary && left >= 2;
        std::string id;
        if (cache) {
            id = key(b,left);
            auto it = table.find(id);
            if (it != table.end()) {
                ++hits;
                return it->second;
            }
        }
        Actions moves;
        std::vector<int> order;
        if (primary) {
            generate(b,moves);
            ensure(!moves.empty());
            auto sorted = rank(b,moves);
            ensure(sorted.size() == moves.size());
            for (const auto &r : sorted) order.push_back(r.index);
            if (last[left]) {
                auto it = std::find_if(order.begin(),order.end(),[&](int i){return moves[i] == *last[left];});
                if (it != order.end()) std::rotate(order.begin(),it,it+1);
            }
            auto kill = std::find_if(order.begin(),order.end(),[&](int i) {
                const auto *unit = b.at(moves[i].to);
                return unit && unit->type == Type::classic && unit->side != b.actor;
            });
            if (kill != order.end()) std::iter_swap(order.begin(),kill);
        } else {
            ensure(b.choice.kind == Prompt::promotion);
            for (int i = 0; i < int(promotions.size()); ++i) order.push_back(i);
        }
        Answer answer{!actor,-1};
        for (int i : order) {
            auto next = step(b,moves,i);
            if (search(next.state,left-int(primary)).wins == actor) {
                if (primary) last[left] = moves[i];
                answer = {actor,i};
                break;
            }
        }
        if (cache) {
            if (table.size() >= 4000000) throw Limit{};
            ensure(table.emplace(std::move(id),answer).second);
        }
        return answer;
    }

    // Traverse the final strategy in *legal* order. A reference can only
    // point to a completed subtree, never to partially explored work.
    void emit(const Board &b, int left, bool winning) {
        const bool primary = b.choice.kind == Prompt::none;
        if (primary && (b.result != Result::ongoing || left == 0)) {
            ensure(won(b.result,target) == winning);
            return;
        }
        if (primary && left == 1 && b.actor == target && !winning) {
            put(safe_leaf);
            ++safe;
            return;
        }
        Answer *entry = nullptr;
        Answer answer{};
        if (primary && left >= 2) {
            auto it = table.find(key(b,left));
            ensure(it != table.end() && it->second.wins == winning);
            entry = &it->second;
            if (entry->emitted) {
                put(0);
                ++references;
                return;
            }
            answer = *entry;
        } else {
            answer = search(b,left);
        }
        const bool pick = ((primary ? b.actor : b.choice.owner) == target) == winning;
        ensure(answer.wins == winning && (answer.selected >= 0) == pick);
        Actions moves;
        if (primary) generate(b,moves);
        const int n = primary ? int(moves.size()) : int(promotions.size());
        ensure(n > 0 && answer.selected < n);
        put(pick ? answer.selected+1 : -n);
        for (int i = pick ? answer.selected : 0; i < (pick ? answer.selected+1 : n); ++i) {
            const auto next = step(b,moves,i);
            ++writes;
            emit(next.state,left-int(primary),winning);
        }
        if (entry) entry->emitted = true;
    }
};

Document solve(const cJSON *item) {
    auto snapshot = decode(field(item,"position"),false);
    auto name = field(item,"side");
    ensure(cJSON_IsString(name));
    const std::string target = name->valuestring;
    ensure(target == "black" || target == "white");
    const auto flag = field(item,"win");
    ensure(cJSON_IsTrue(flag) && !cJSON_GetObjectItemCaseSensitive(item,"first"));
    Trial t{reserve_ids(snapshot,96),target == "white" ? Side::white : Side::black,
            integer(field(item,"limit"),100000000)};
    int depth = integer(field(item,"depth"),max_depth);
    const char *status;
    int search_work = 0;
    try {
        eligible(snapshot.board);
        bool winning = t.search(snapshot.board,depth).wins;
        search_work = t.work;
        t.emit(snapshot.board,depth,winning);
        status = winning ? "won" : "survives";
    } catch (Limit &) {
        status = "limit";
        t.tokens.clear();
    } catch (Unsupported &) {
        status = "unsupported";
        t.tokens.clear();
    }
    auto route = list();
    for (int k : t.tokens) add(route, number(k));
    return Document(record({{"status",text(status)},{"tokens",route},{"work",number(t.work)},
        {"search",number(search_work)},{"entries",number(t.table.size())},{"hits",number(t.hits)},
        {"tests",number(t.attempts)},{"commands",number(t.writes)},{"references",number(t.references)},
        {"safe",number(t.safe)}}), cJSON_Delete);
}
}

int main() try {
    const auto tests = parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    ensure(cJSON_IsArray(tests.get()));
    const cJSON *item;
    int n = 0;
    std::cout << '[';
    cJSON_ArrayForEach(item,tests.get()) {
        if (n++) std::cout << ',';
        std::cout << print(solve(item));
    }
    std::cout << "]\n";
} catch (...) {
    std::cerr << "Invalid Classic question\n";
    return 1;
}
