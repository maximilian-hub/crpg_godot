// Observe the existing move order and immediate-win filter in isolation.
// This driver never calls search, evaluates a position or chooses a move.
#include "judgment.hpp"
#include "search_json.hpp"
#include <iostream>
#include <iterator>

using namespace dupre;
using namespace dupre::wire;

int main() try {
    auto input = parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    if (!cJSON_IsArray(input.get())) throw std::invalid_argument("positions");
    Document results(list(),cJSON_Delete);
    const cJSON *item = nullptr;
    cJSON_ArrayForEach(item,input.get()) {
        const auto s = decode(item,false);
        const auto &b = s.board;
        Actions legal;
        generate(b,legal);
        const Piece *victim = threatened(b);
        auto order = list(), screen = list();
        for (const auto &r : rank(b,legal)) add(order,number(r.index));
        if (victim) for (size_t i = 0; i < legal.size(); ++i)
            if (candidate(b,legal[i],*victim)) add(screen,number(i));
        add(results.get(),record({{"legal",descriptors(s,legal).release()}, {"order",order}, {"screen",screen}}));
    }
    std::cout << print(results) << '\n';
    return 0;
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
