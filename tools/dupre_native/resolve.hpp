#pragma once

#include "board.hpp"
#include <variant>

namespace dupre {
// Every branch shares the same immutable ID table. Preallocate pairs of
// piece/entity names once per request, selected by the board's own counter.
struct IdSupply {
    std::uint32_t first;
    Id base, pairs;
};

struct Command {
    Action action{};
    Prompt answer{};
    Type promotion{};
    Square target = absent;
};

enum class Status { rejected, completed, pending, unsupported };
struct Step {
    Board state;
    Status status = Status::rejected;
};

// Structured trace fields are constructed only for eventful resolution.
struct Name { Id id; };
struct Point { Square sq; };
struct Targets { std::array<Square, 9> data; Byte count; };
struct PromotionOptions {};
using Value = std::variant<int, std::uint32_t, bool, const char *, Side, Type, Name, Point, Targets, PromotionOptions>;
struct Field { const char *key; Value value; };
struct Event { const char *kind; std::vector<Field> data; };
using Events = std::vector<Event>;

Step resolve(const Board &parent, const Command &cmd, const IdSupply &supply, Events *events = nullptr);
} // namespace dupre
