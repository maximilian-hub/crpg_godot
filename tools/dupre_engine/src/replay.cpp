// Offline conformance driver. Run every submitted command twice, with and
// without events. No expected states, move lists, policies or scores as inputs.
#include "codec.hpp"
#include <cstring>
#include <iostream>
#include <iterator>
#include <stdexcept>

using namespace dupre;
using wire::Document;

namespace {
void check(bool ok, const char *message) {
    if (!ok) throw std::runtime_error(message);
}
const cJSON *get(const cJSON *o, const char *key) {
    const cJSON *item = cJSON_GetObjectItemCaseSensitive(o, key);
    check(item, key);
    return item;
}
Document object() { return Document(cJSON_CreateObject(), cJSON_Delete); }
Document array() { return Document(cJSON_CreateArray(), cJSON_Delete); }
void put(Document &o, const char *key, Document child) { cJSON_AddItemToObject(o.get(), key, child.release()); }
Document copy(const cJSON *v) { return Document(cJSON_Duplicate(v, true), cJSON_Delete); }
Document wrap(const char *key, const cJSON *v) {
    auto dst = object();
    put(dst, key, copy(v));
    return dst;
}

void indexes(const Board &b) {
    const auto &p = b.pursuit;
    for (Square at = 0; at < 64; ++at) {
        const bool black = (p.black_marks >> at) & 1;
        if (p.marks[at]) check(p.source(black ? Side::black : Side::white), "orphan mark");
        else check(!black, "stale mark color");
    }
    for (int i = 0; i < p.count; ++i) {
        const auto &w = p.shots[i];
        const Piece *target = b.find(w.target);
        if (!target) for (const auto &cargo : b.stored)
            if (cargo.piece.id == w.target) target = &cargo.piece;
        check(w.id && w.target && target && target->side != w.owner && b.find(p.source(w.owner)), "orphan pursuit");
        check(w.mortars_before <= b.mortar_count && (!i || p.shots[i-1].mortars_before <= w.mortars_before),
              "lost mortar order");
    }
    int occupied = 0;
    for (Square sq = 0; sq < 64; ++sq) {
        if (!b.cells[sq]) continue;
        check(b.cells[sq] <= b.count && b.at(sq)->at == sq, "stale occupancy");
        ++occupied;
    }
    check(occupied == b.count, "wrong piece count");
    for (int i = 0; i < b.count; ++i) {
        const Piece &p = b.pieces[i];
        check(p.at < 64 && b.at(p.at) == &p && p.id && b.find(p.id) == &p, "stale slot or identity");
    }
}

struct Replay {
    wire::Snapshot s;
    IdSupply ids;
    const cJSON *reject_options = nullptr;
    explicit Replay(const cJSON *v, bool detailed) : s(wire::decode(v, detailed)), ids(wire::reserve_ids(s, 32)) {
        // The extended oracle also records the ordering of mortars without Wraiths.
        if (!detailed) s.include_order = true;
    }

    Document legal_list() const {
        Actions actions;
        generate(s.board, actions);
        return wire::descriptors(s, actions);
    }

    Document state() const {
        indexes(s.board);
        auto out = wire::encode(s, true);
        put(out, "legal", legal_list());
        return out;
    }

    bool legal_answer(const cJSON *input) const {
        const auto step = resolve(s.board, wire::command(s, input), ids);
        return step.status != Status::rejected;
    }

    Document apply(const cJSON *raw, bool follow) {
        auto out = wrap("command", raw);
        const Command command = wire::command(s, raw);
        const Board parent = s.board;
        unsigned char before[sizeof(Board)];
        std::memcpy(before, &s.board, sizeof before);
        Events events;
        const Step loud = resolve(s.board, command, ids, &events);
        check(!std::memcmp(before, &s.board, sizeof before), "mutated parent (trace)");
        const Step quiet = resolve(s.board, command, ids);
        check(!std::memcmp(before, &s.board, sizeof before), "mutated parent (silent)");
        check(loud.status == quiet.status, "status mismatch");
        check(loud.state.streams == parent.streams, "random stream changed");
        put(out, "events", wire::trace(s, events));
        if (loud.status == Status::rejected || loud.status == Status::unsupported) {
            check(events.empty(), "partial event stream");
            const auto original = state();
            for (const auto *result : {&quiet, &loud}) {
                s.board = result->state;
                check(cJSON_Compare(original.get(), state().get(), true), "failed command changed state");
            }
            s.board = parent;
            cJSON_AddStringToObject(out.get(), "status", loud.status == Status::rejected ? "rejected" : "unsupported");
            cJSON_AddBoolToObject(out.get(), "unchanged", true);
            return out;
        }
        s.board = quiet.state;
        const auto silent = state();
        s.board = loud.state;
        auto after = state();
        check(cJSON_Compare(silent.get(), after.get(), true), "silent transition diverged");
        check((loud.status == Status::pending) == (s.board.choice.kind != Prompt::none), "bad prompt status");
        put(out, "state", std::move(after));
        put(out, "resolved_colors", array());
        cJSON_AddStringToObject(out.get(), "status", loud.status == Status::pending ? "pending" : "completed");
        if (loud.status == Status::pending) {
            const auto *options = get(get(get(out.get(), "state"), "choice"), "options");
            auto invalid = object();
            if (reject_options) {
                const char *key = s.board.choice.kind == Prompt::promotion ? "promotion" : "raise_dead";
                put(invalid, "option", copy(get(reject_options, key)));
            } else if (s.board.choice.kind == Prompt::promotion)
                cJSON_AddStringToObject(invalid.get(), "option", "not_a_piece");
            else {
                const int offboard[] = {-1, -1};
                cJSON_AddItemToObject(invalid.get(), "option", cJSON_CreateIntArray(offboard, 2));
            }
            check(!legal_answer(invalid.get()), "expected invalid choice");
            put(out, "rejected", apply(invalid.get(), false));
            auto answers = array();
            const cJSON *option = nullptr;
            cJSON_ArrayForEach(option, options) {
                const auto pick = wrap("option", option);
                cJSON_AddItemToArray(answers.get(), apply(pick.get(), false).release());
            }
            put(out, "answers", std::move(answers));
        }
        if (!follow) s.board = parent;
        return out;
    }

    Document batch(const cJSON *commands, bool follow) {
        check(cJSON_IsArray(commands), "expected commands");
        const Board parent = s.board;
        auto steps = array();
        const cJSON *cmd = nullptr;
        cJSON_ArrayForEach(cmd, commands) cJSON_AddItemToArray(steps.get(), apply(cmd, follow).release());
        s.board = parent;
        return steps;
    }

    Document replay(const cJSON *item) {
        auto out = object();
        reject_options = get(item, "reject_options");
        put(out, "id", copy(get(item, "id")));
        put(out, "initial", state());
        auto roots = array();
        const auto moves = legal_list();
        const cJSON *a = nullptr;
        cJSON_ArrayForEach(a, moves.get()) {
            const auto cmd = wrap("action", a);
            cJSON_AddItemToArray(roots.get(), apply(cmd.get(), false).release());
        }
        put(out, "roots", std::move(roots));
        put(out, "rejected", batch(get(item, "reject"), false));
        auto lines = object();
        const cJSON *line = nullptr;
        cJSON_ArrayForEach(line, get(item, "lines")) put(lines, line->string, batch(line, true));
        put(out, "lines", std::move(lines));
        return out;
    }
};
} // namespace

int main(int argc, char **argv) try {
    const std::string mode = argc == 2 ? argv[1] : "";
    check(mode == "replay" || mode == "samples", "expected replay or samples");
    const std::string text(std::istreambuf_iterator<char>(std::cin), {});
    check(text.find('\0') == std::string::npos && text.find("\\u0000") == std::string::npos, "embedded zero");
    Document input(cJSON_ParseWithOpts(text.c_str(), nullptr, true), cJSON_Delete);
    check(cJSON_IsArray(input.get()), "expected array");
    std::cout << '[';
    const cJSON *item = nullptr;
    int i = 0;
    cJSON_ArrayForEach(item, input.get()) {
        Replay r(get(item, mode == "replay" ? "position" : "state"), mode == "samples");
        auto result = mode == "replay" ? r.replay(item) : r.batch(get(item, "commands"), false);
        std::unique_ptr<char, decltype(&cJSON_free)> json(cJSON_PrintUnformatted(result.get()), cJSON_free);
        check(json != nullptr, "serialization failed");
        if (i++) std::cout << ',';
        std::cout << json.get();
    }
    std::cout << "]\n";
    return 0;
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
