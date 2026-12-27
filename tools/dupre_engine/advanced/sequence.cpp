// Exercise the actual resolver and reaction policy across successive
// primaries on one continuous board. Never deserialize a pending state.
#include "judgment.hpp"
#include "search_json.hpp"
#include <iostream>
#include <iterator>

namespace {
using namespace dupre;
using namespace dupre::wire;

Document play(const cJSON *test) {
    auto s = decode(field(test,"position"),false);
    const auto ids = reserve_ids(s,32);
    Document turns(list(),cJSON_Delete);
    const auto *moves = field(test,"commands");
    if (!cJSON_IsArray(moves) || cJSON_GetArraySize(moves)!=2)
        throw std::runtime_error("Expected two actions");
    const cJSON *m = nullptr;
    cJSON_ArrayForEach(m,moves) {
        auto step = resolve(s.board,command(s,m),ids);
        Document picked(list(),cJSON_Delete);
        while (step.status==Status::pending) {
            const Command cmd = policy(step.state);
            if ((cmd.answer!=Prompt::split && cmd.answer!=Prompt::raise_dead) ||
                    cmd.answer!=step.state.choice.kind || cmd.target>=absent ||
                    cJSON_GetArraySize(picked.get())>=2)
                throw std::runtime_error("Unexpected prompt");
            auto square = list();
            add(square,number(row(cmd.target)));
            add(square,number(col(cmd.target)));
            add(picked.get(),square);
            step = resolve(step.state,cmd,ids);
        }
        if (step.status!=Status::completed) throw std::runtime_error("Action failed");
        s.board = step.state;
        add(turns.get(),record({{"picks",picked.release()},{"position",encode(s,false).release()}}));
    }
    return turns;
}
}

int main() try {
    const auto data = dupre::wire::parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    if (!cJSON_IsArray(data.get())) return 2;
    const cJSON *item = nullptr;
    std::cout << '[';
    int i=0;
    cJSON_ArrayForEach(item,data.get()) {
        if (i++) std::cout << ',';
        std::cout << dupre::wire::print(play(item));
    }
    std::cout << "]\n";
    return 0;
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
