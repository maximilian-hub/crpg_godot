#pragma once

#include "board.hpp"
#include <cstddef>
#include <variant>

namespace dupre {
// Every branch shares the same immutable ID table. Preallocate pairs of
// piece/entity names plus an effect pool for Wraith boards only.
struct IdSupply {
    std::uint32_t first;
    Id base, pairs, effects;
};

struct Command {
    Action action{};
    Prompt answer{};
    Type selection{}; // promotion or movement type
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
struct GrantOptions {};
using Value = std::variant<std::nullptr_t, int, std::uint32_t, bool, const char *, Side, Type, Name, Point, Piece, Targets, PromotionOptions, GrantOptions>;
struct Field { const char *key; Value value; };
struct Event { const char *kind; std::vector<Field> data; };
using Events = std::vector<Event>;

Step resolve(const Board &parent, const Command &cmd, const IdSupply &supply, Events *events = nullptr);

namespace detail {
void generated_into(Step &out, const Board &parent, Action route, const IdSupply &ids);
// Search only. The route must have been emitted by generate(parent) or
// verified by legal(parent,route). Never accept a submitted command here.
Step resolve_generated(const Board &parent, Action route, const IdSupply &supply);
}
} // namespace dupre
