// A pending Wraith position is intentionally invalid as a public input.
// Reach it from the legal primary in the real resolver, then ask the same
// policy that the worker calls. The transport and state checks stay intact.
#include "judgment.hpp"
#include "search_json.hpp"
#include <iostream>
#include <iterator>

namespace {
using namespace dupre;
using namespace dupre::wire;

Document observe(const cJSON *item) {
    auto s = decode(field(item,"position"),false);
    s.include_order = cJSON_IsTrue(field(item,"order"));
    const auto ids = reserve_ids(s,32);
    const auto *steps = field(item,"steps");
    if (!cJSON_IsArray(steps) || cJSON_GetArraySize(steps)<1 || cJSON_GetArraySize(steps)>2)
        throw std::runtime_error("expected a hit and optional first placement");
    const cJSON *v = nullptr;
    cJSON_ArrayForEach(v,steps) {
        const auto turn = resolve(s.board,command(s,v),ids);
        if (turn.status != Status::pending || turn.state.choice.kind!=Prompt::split)
            throw std::runtime_error("expected a Split response");
        s.board = turn.state;
    }
    const Command cmd = policy(s.board);
    if (cmd.answer!=Prompt::split || cmd.target>=absent)
        throw std::runtime_error("invalid answer");
    const auto a = list();
    add(a,number(row(cmd.target)));
    add(a,number(col(cmd.target)));
    return Document(record({{"state",encode(s,true).release()},{"policy",a}}),cJSON_Delete);
}
}

int main() try {
    const auto input = dupre::wire::parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    if (!cJSON_IsArray(input.get())) throw std::invalid_argument("expected array");
    const cJSON *v = nullptr;
    std::cout << '[';
    int i = 0;
    cJSON_ArrayForEach(v,input.get()) {
        if (i++) std::cout << ',';
        std::cout << dupre::wire::print(observe(v));
    }
    std::cout << "]\n";
    return 0;
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
