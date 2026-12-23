// Standalone test driver. Include the engine here to exercise its actual
// frontier and fallback without changing normal search entry or the worker.
#include "search.cpp"
#include "search_json.hpp"
#include <iostream>
#include <iterator>

namespace dupre {
namespace {
using namespace wire;

void require(bool ok, const char *what) {
    if (!ok) throw std::logic_error(what);
}

Node inspect(const cJSON *item, bool details) {
    auto s = decode(item,false);
    const auto &b = s.board;
    const auto ids = reserve_ids(s,32);
    Actions legal;
    generate(b,legal);
    require(b.result == Result::ongoing && b.pursuit.present() && !legal.empty(),"expected Wraith roots");
    auto index = [&](Action a) {
        const auto i = std::find(legal.begin(),legal.end(),a);
        require(i != legal.end(),"invalid action");
        return static_cast<int>(i-legal.begin());
    };
    auto order = list(), nominees = list(), wins = list(), prompts = list();
    for (const auto &r : rank(b,legal)) add(order,number(r.index));
    const auto test = threatened(b);
#ifdef PREVIOUS
    const bool active = test != nullptr;
#else
    const bool active = test.target != nullptr;
#endif
    int witness = -1, checks = 0, pending = 0;
    for (int i = 0; i < static_cast<int>(legal.size()); ++i) {
        const auto a = legal[i];
#ifdef PREVIOUS
        const bool nominated = active && candidate(b,a,*test);
#else
        const bool nominated = active && candidate(b,a,test);
#endif
        // Independent exhaustive comparison. No expected actions or
        // successor positions enter this executable.
        const Step step = resolve(b,Command{a},ids);
        require(step.status == Status::pending || step.status == Status::completed,"unresolved action");
        const bool prompt = step.status == Status::pending;
        const bool lethal = !prompt && won(step.state.result,b.actor);
        if (lethal) add(wins,number(i));
        if (prompt) add(prompts,number(i));
        if (!nominated) continue;
        add(nominees,number(i));
        if (witness >= 0) continue;
        ++checks;
        if (prompt) ++pending;
        if (lethal) witness = i;
    }

    // Verify both score signs and ensure alpha/beta cutoffs skip work.
    // A stopped command is never allowed to turn into a terminal witness.
    for (bool maximize : {true,false}) {
        Board root = b;
        if (!maximize) root.actor = b.actor == Side::white ? Side::black : Side::white;
        Limits limits;
        Engine e{root,ids,limits};
        const auto line = e.frontier(b,{-infinity,infinity,maximize},3);
        const auto &counts = e.out.extension;
        require(line.count == int(witness >= 0) && counts.tested == 1 && counts.lists == active &&
                counts.resolutions == checks && e.out.counts.resolutions == checks &&
                counts.wins == line.count && counts.pending == pending &&
                counts.wins + counts.pending + counts.nonwins == checks,"wrong frontier work");
        if (witness >= 0)
            require(index(line.moves[0].action) == witness && !line.moves[0].promotion &&
                    line.score == (maximize ? victory-4 : 4-victory),"false terminal claim");
        else require(line.score == evaluate(b,root.actor,3),"changed static value");
        if (!details) continue;
        const int score = evaluate(b,root.actor,3);
        Engine cutoff{root,ids,limits};
        const auto quiet = cutoff.frontier(b,{score-int(maximize),score+int(!maximize),maximize},3);
        require(!quiet.count && quiet.score == score && cutoff.out.extension.skipped == 1 &&
                !cutoff.out.counts.resolutions,"lost cutoff");
        if (checks) {
            for (Stop reason : {Stop::work,Stop::clock,Stop::cancelled}) {
                Limits stop;
                std::atomic<bool> cancelled{true};
                if (reason == Stop::work) stop.work = checks-1;
                if (reason == Stop::clock) stop.deadline = Clock::time_point::min();
                if (reason == Stop::cancelled) stop.cancel = &cancelled;
                Engine limited{root,ids,stop};
                try {
                    limited.frontier(b,{-infinity,infinity,maximize},3);
                    throw std::logic_error("missed stop");
                } catch (Stop actual) {
                    require(actual == reason && !limited.out.extension.wins &&
                            limited.out.counts.resolutions == (reason == Stop::work ? checks-1 : 0),
                            "incorrect interruption");
                }
            }
        }
    }
    Engine fallback{b,ids,Limits{}};
    fallback.legal = legal;
    fallback.fallback();
    require(!fallback.out.scored && fallback.out.selected.count == 1,"fallback");
    auto result = record({{"actions",number(legal.size())},{"wins",wins},{"prompts",prompts},
        {"order",order},{"screen",nominees},{"active",cJSON_CreateBool(active)},
        {"checks",number(checks)},{"witness",number(witness)},
        {"fallback",number(index(fallback.out.selected.moves[0].action))}});
    cJSON_AddItemToObject(result,"legal",descriptors(s,legal).release());
    return result;
}
} // namespace
} // namespace dupre

int main(int argc, char **argv) try {
    using namespace dupre;
    const auto input = wire::parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    if (!cJSON_IsArray(input.get()) || argc != 2) throw std::invalid_argument("expected positions");
    const bool details = std::string(argv[1]) == "roots";
    std::cout << '[';
    const cJSON *item = nullptr;
    int i = 0;
    cJSON_ArrayForEach(item,input.get()) {
        if (i++) std::cout << ',';
        std::cout << wire::print(wire::Document(inspect(item,details),cJSON_Delete));
    }
    std::cout << "]\n";
    return 0;
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
