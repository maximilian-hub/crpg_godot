// Test executable only. Pass JSON on stdin. No game files, lookup tables
// of answers, case names or calls to the Godot model.
#include "codec.hpp"
#include <cstring>
#include <iostream>
#include <iterator>
#include <stdexcept>

using namespace dupre;
using wire::Document;

namespace {
Document inspect(const cJSON *input, bool detailed, const cJSON *commands, bool only_actions) {
    const auto snapshot = wire::decode(input, detailed);
    const auto &board = snapshot.board;
    unsigned char before[sizeof(Board)];
    std::memcpy(before, &board, sizeof board);
    Actions actions;
    actions.reserve(96);
    generate(board, actions);
    if (has_action(board) != !actions.empty()) throw std::logic_error("pass disagreement");
    auto legal = wire::descriptors(snapshot, actions);
    const cJSON *a = nullptr;
    cJSON_ArrayForEach(a, legal.get()) {
        if (!wire::accepts(snapshot, a)) throw std::logic_error("generated command rejected");
    }
    Document accepted(cJSON_CreateArray(), cJSON_Delete);
    cJSON_ArrayForEach(a, commands) {
        cJSON_AddItemToArray(accepted.get(), cJSON_CreateBool(wire::accepts(snapshot, a)));
    }
    // Also exercise a copied board and reused output storage.
    Board child = board;
    Actions repeat;
    generate(child, repeat);
    if (actions != repeat) throw std::logic_error("copy disagreement");
    child.result = Result::draw;
    generate(child, repeat);
    if (!repeat.empty() || has_action(child)) throw std::logic_error("terminal move");
    if (std::memcmp(before, &board, sizeof board) != 0) throw std::logic_error("mutated parent");
    if (only_actions) return legal;
    Document out(cJSON_CreateObject(), cJSON_Delete);
    cJSON_AddItemToObject(out.get(), "legal", legal.release());
    cJSON_AddItemToObject(out.get(), "state", wire::encode(snapshot, detailed).release());
    cJSON_AddItemToObject(out.get(), "accepted", accepted.release());
    return out;
}
} // namespace

int main(int argc, char **argv) try {
    const std::string mode = argc == 2 ? argv[1] : "";
    if (mode != "legal" && mode != "states" && mode != "public" && mode != "controls")
        throw std::invalid_argument("expected legal, states, public or controls");
    const std::string text(std::istreambuf_iterator<char>(std::cin), {});
    if (text.find('\0') != std::string::npos || text.find("\\u0000") != std::string::npos)
        throw std::invalid_argument("embedded zero");
    Document input(cJSON_ParseWithOpts(text.c_str(), nullptr, true), cJSON_Delete);
    if (!cJSON_IsArray(input.get())) throw std::invalid_argument("expected JSON array");
    std::cerr << "board_bytes=" << sizeof(Board) << " action_bytes=" << sizeof(Action) << '\n';
    std::cout << '[';
    int index = 0;
    const cJSON *item = nullptr;
    cJSON_ArrayForEach(item, input.get()) {
        Document result(nullptr, cJSON_Delete);
        try {
            if (mode == "controls") {
                const auto *state = cJSON_GetObjectItemCaseSensitive(item, "state");
                const auto *commands = cJSON_GetObjectItemCaseSensitive(item, "commands");
                if (!state || !cJSON_IsArray(commands)) throw std::invalid_argument("invalid control");
                result = inspect(state, true, commands, false);
            } else {
                result = inspect(item, mode != "public", nullptr, mode == "legal");
            }
        } catch (const std::invalid_argument &e) {
            if (mode != "controls") {
                std::cerr << "input[" << index << "] ";
                throw;
            }
            result.reset(cJSON_CreateObject());
            cJSON_AddStringToObject(result.get(), "error", e.what());
        }
        std::unique_ptr<char, decltype(&cJSON_free)> json(cJSON_PrintUnformatted(result.get()), cJSON_free);
        if (!json) throw std::bad_alloc();
        if (index++) std::cout << ',';
        std::cout << json.get();
    }
    std::cout << "]\n";
    return 0;
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
