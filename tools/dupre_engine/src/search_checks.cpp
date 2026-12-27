// Offline differential checks. The search extension does not link this file.
#include "search.hpp"
#include "search_wire.hpp"
#include "search_json.hpp"
#include <cmath>
#include <iostream>
#include <iterator>

namespace {
using namespace dupre;
using namespace dupre::wire;

Document judgment(const cJSON *item) {
    const auto s = decode(field(item,"state"),true);
    const Board &b = s.board;
    if (b.pursuit.present()) throw std::invalid_argument("Wraith evaluation unavailable");
    auto scores = list(), squares = list(), ranked = list(), candidates = list(), values = list();
    for (Side color : {Side::white, Side::black})
        for (int ply : {0,3,4}) add(scores,number(evaluate(b,color,ply)));
    for (int i = 0; i < b.count; ++i) {
        auto hits = list();
        for (Square sq = 0; sq < 64; ++sq) if (attacks(b,b.pieces[i],sq)) add(hits,number(sq));
        add(squares,hits);
    }
    Actions legal;
    generate(b,legal);
    for (const Ranked &r : rank(b,legal)) {
        auto row = list();
        add(row,move(s,r.action));
        for (int value : {r.index,r.category,r.priority}) add(row,number(value));
        add(ranked,row);
    }
    const auto test = threatened(b);
    if (test.target) for (size_t i = 0; i < legal.size(); ++i)
        if (candidate(b,legal[i],test)) add(candidates,number(i));
    const Command cmd = policy(b);
    Node answer;
    if (cmd.answer == Prompt::raise_dead || cmd.answer == Prompt::split || cmd.answer == Prompt::release) {
        answer = list();
        add(answer,number(row(cmd.target)));
        add(answer,number(col(cmd.target)));
        if (cmd.answer == Prompt::raise_dead) for (int i = 0; i < b.choice.count; ++i)
            add(values,number(std::lround(100*raise_score(b,b.choice.targets[i]))));
    } else if (cmd.answer == Prompt::grant) {
        answer = text(cmd.selection == Type::pawn ? "pawn" : cmd.selection == Type::knight ? "knight" :
                      cmd.selection == Type::bishop ? "bishop" : "rook");
    } else answer = cmd.answer == Prompt::promotion && cmd.selection == Type::queen ?
                        text("queen") : cJSON_CreateNull();
    return Document(record({{"id",cJSON_Duplicate(field(item,"id"),true)},{"scores",scores},
        {"attacks",squares},{"ranked",ranked},{"screen",cJSON_CreateBool(test.target != nullptr)},
        {"candidates",candidates},{"policy",answer},{"values",values}}),cJSON_Delete);
}
} // namespace

int main(int argc, char **argv) try {
    const std::string mode = argc == 2 ? argv[1] : "";
    const auto input = parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    if (!cJSON_IsArray(input.get())) throw std::invalid_argument("expected array");
    std::cout << '[';
    const cJSON *item = nullptr;
    int i = 0;
    cJSON_ArrayForEach(item,input.get()) {
        if (i++) std::cout << ',';
        if (mode == "judgment") std::cout << print(judgment(item));
        else if (mode == "search" || mode == "control") {
            Document request(cJSON_Duplicate(item,true),cJSON_Delete);
            std::cout << think(print(request),true,Clock::now(),nullptr,nullptr,true,mode == "search");
        } else if (mode == "cancel") {
            auto s = decode(item,false);
            const auto ids = reserve_ids(s,32);
            std::atomic<bool> cancelled{true};
            Limits limits;
            limits.cancel = &cancelled;
            auto r = search(s.board,ids,limits);
            if (r.stop != Stop::cancelled || r.selected.count || r.scored || !r.iterations.empty() ||
                r.counts.resolutions) throw std::runtime_error("cancelled decision escaped");
            std::cout << "true";
        } else throw std::invalid_argument("unknown check");
    }
    std::cout << "]\n";
    return 0;
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
