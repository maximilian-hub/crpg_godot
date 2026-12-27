// Offline strategy proposals. Only proof.gd can award credit.
// No static value, assumed reactions or ply parity in the outcome test.
#include "search_json.hpp"
#include "judgment.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <iterator>
#include <optional>

namespace {
using namespace dupre;
using namespace dupre::wire;
constexpr int maximum = 24;
struct Exhausted {};

void require(bool ok, const char *message) {
    if (!ok) throw std::invalid_argument(message);
}

int checked(const cJSON *item, int lo, int hi) {
    require(cJSON_IsNumber(item) && item->valuedouble >= lo && item->valuedouble <= hi &&
            item->valuedouble == item->valueint, "size");
    return item->valueint;
}

int options(const Choice &c) {
    if (c.kind == Prompt::promotion) return promotions.size();
    if (c.kind == Prompt::grant) return grant_options.size();
    return c.count;
}

Command answer(const Choice &c, int i) {
    Command cmd{};
    cmd.answer = c.kind;
    if (c.kind == Prompt::promotion) cmd.selection = promotions[i];
    else if (c.kind == Prompt::grant) cmd.selection = grant_options[i];
    else cmd.target = c.targets[i];
    return cmd;
}

struct Goal {
    const Board &initial;
    const IdSupply ids;
    Side side;
    bool win;
    int limit, depth;
    int work{}, first = -1;
    std::array<std::optional<Action>,maximum> guide{}, previous{};
    std::vector<int> tokens{};

    // A guide changes only the order of legal attempts. If it fails,
    // try the remaining moves. The defender is always expanded in full.
    std::vector<int> order(const Board &b, const Actions &actions, int ply) {
        auto priority = rank(b,actions);
        std::vector<int> result;
        for (const auto &item : priority) result.push_back(item.index);
        auto promote = [&](const std::optional<Action> &hint) {
            if (!hint) return;
            auto it = std::find_if(result.begin(),result.end(),[&](int i){return actions[i] == *hint;});
            if (it != result.end()) std::rotate(result.begin(),it,it+1);
        };
        promote(guide[ply]);
        promote(previous[ply]);
        // A lethal contact is often available at a different square
        // across siblings. Try it before a longer strategy.
        if (win) std::stable_partition(result.begin(),result.end(),[&](int i) {
            const auto *victim = b.at(actions[i].to);
            return victim && victim->side != side && king(victim->type);
        });
        return result;
    }

    bool propose(const Board &b, int ply, int commands) {
        const bool primary = b.choice.kind == Prompt::none;
        if (primary && b.result != Result::ongoing)
            return win ? won(b.result,side) : (won(b.result,side) || b.result == Result::draw);
        if (primary && ply == depth) return !win;
        if (commands >= 128 || tokens.size() >= 2000000) throw Exhausted{};
        const bool pick = (primary ? b.actor : b.choice.owner) == side;
        Actions legal;
        if (primary) generate(b,legal);
        const int count = primary ? int(legal.size()) : options(b.choice);
        if (!count) return false;
        const auto start = tokens.size();
        tokens.push_back(-count);
        std::vector<int> indices;
        if (primary && pick) {
            indices = order(b,legal,ply);
            if (!commands && first >= 0) {
                require(first < count,"missing root");
                indices = {first};
            }
        }
        const bool screen = primary && pick && win && ply == depth-1;
        const WinScreen hints = screen ? threatened(b) : WinScreen{};
        for (int k = 0; k < (indices.empty() ? count : int(indices.size())); ++k) {
            const int i = indices.empty() ? k : indices[k];
            if (screen && (!hints.target || !candidate(b,legal[i],hints))) continue;
            if (work >= limit) throw Exhausted{};
            ++work;
            Step step = primary ? detail::resolve_generated(b,legal[i],ids) : resolve(b,answer(b.choice,i),ids);
            const bool ok = (step.status == Status::completed || step.status == Status::pending) &&
                step.state.streams == initial.streams && propose(step.state,ply+int(primary),commands+1);
            if (ok && pick) {
                if (primary) previous[ply] = legal[i];
                tokens[start] = i+1;
                return true;
            }
            if (!ok && !pick) {
                tokens.resize(start);
                return false;
            }
        }
        if (pick) tokens.resize(start);
        return !pick;
    }
};

Document solve(const cJSON *test) {
    auto s = decode(field(test,"position"),false);
    const auto ids = reserve_ids(s,96);
    auto label = field(test,"side");
    auto objective = field(test,"win");
    require(cJSON_IsString(label) && cJSON_IsBool(objective),"invalid labels");
    const std::string side = label->valuestring;
    require(side == "white" || side == "black","unknown side");
    Goal goal{s.board,ids,side == "white" ? Side::white : Side::black,cJSON_IsTrue(objective) != 0,
              checked(field(test,"limit"),0,1000000000),checked(field(test,"depth"),0,maximum)};
    if (auto f = cJSON_GetObjectItemCaseSensitive(test,"first")) {
        require(s.board.actor == goal.side && goal.depth > 0, "cannot constrain adversary");
        goal.first = checked(f,0,10000);
    }
    // Hints for newly created pieces can be omitted. Attempt a hint
    // only if its action was generated from the current position.
    if (auto moves = cJSON_GetObjectItemCaseSensitive(test,"guide")) {
        const cJSON *m;
        int ply = 0;
        cJSON_ArrayForEach(m,moves) {
            if (ply >= maximum) break;
            const auto *name = field(m,"piece_id");
            require(cJSON_IsString(name),"move");
            auto square_at = [](const cJSON *v) {
                return square(checked(cJSON_GetArrayItem(v,0),0,7),checked(cJSON_GetArrayItem(v,1),0,7));
            };
            auto path = field(m,"path");
            auto p = s.board.find(s.lookup(name->valuestring));
            if (p) goal.guide[ply] = Action{p->id,square_at(field(m,"from")),square_at(field(m,"target")),p->side,
                Kind(checked(field(m,"kind"),0,1)),cJSON_GetArraySize(path)==2?square_at(cJSON_GetArrayItem(path,0)):absent};
            ++ply;
        }
    }
    const char *status = "unknown";
    try {
        if (goal.propose(s.board,0,0)) status = "candidate";
    } catch (Exhausted &) {
        status = "limit";
        goal.tokens.clear();
    }
    auto path = list();
    for (int k : goal.tokens) add(path,number(k));
    return Document(record({{"status",text(status)},{"work",number(goal.work)},{"tokens",path}}),cJSON_Delete);
}
}

int main() try {
    const auto tests = parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    require(cJSON_IsArray(tests.get()), "expected list");
    const cJSON *item;
    std::cout << '[';
    int n = 0;
    cJSON_ArrayForEach(item,tests.get()) {
        if (n++) std::cout << ',';
        std::cout << print(solve(item));
    }
    std::cout << "]\n";
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
