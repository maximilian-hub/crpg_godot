#pragma once

#include <array>
#include <cstdint>
#include <type_traits>
#include <vector>

// Offline v1 slice. All state needed by a descendant is copied by value.
// A request owns the immutable names behind the numeric IDs. No Godot,
// parser nodes or dynamic storage in a board or an action.
namespace dupre {
using Byte = std::uint8_t;
using Id = std::uint16_t; // zero means absent
using Square = Byte;
constexpr Square absent = 64;
constexpr bool inside(int r, int c) { return r >= 0 && r < 8 && c >= 0 && c < 8; }
constexpr Square square(int r, int c) { return static_cast<Square>(r * 8 + c); }
constexpr int row(Square s) { return s / 8; }
constexpr int col(Square s) { return s % 8; }

enum class Side : Byte { white, black };
enum class Type : Byte { pawn, bone, knight, bishop, rook, queen, classic, cannon, necromancer };
enum class Kind : Byte { move, ability };
enum class Result : Byte { ongoing, white, black, draw };
enum class Prompt : Byte { none, promotion, raise_dead };
constexpr bool king(Type t) { return t == Type::classic || t == Type::cannon || t == Type::necromancer; }
constexpr std::array<Type, 4> promotions{Type::queen, Type::rook, Type::bishop, Type::knight};

struct Piece {
    Id id{};
    Type type{};
    Side side{};
    Square at{};
    Byte max_hp{}, hp{}, power{}, stun_timer{}, cooldown{}, scheduled{};
    bool moved{}, stunned{}, reset_pending{}, initial_pending{};
};

struct History {
    Id id{}; // may name a pawn that has already promoted
    Type type{};
    Side side{};
    Square from = absent, to = absent;
};

struct Mortar {
    std::uint32_t landing{};
    Id id{};
    Square anchor{};
    Side owner{};
};

struct Choice {
    Prompt kind{};
    Id caller{}, primary{};
    Side owner{}, actor{};
    std::uint32_t sequence{};
    // Only the actor's Raise Dead may wait behind the other king's
    // reaction to the same capture. Its targets depend on the first answer.
    Id waiting{};
    std::uint32_t waiting_sequence{};
    Square event = absent;
    // Promotion always offers the four ordered types in promotions.
    std::array<Square, 9> targets{};
    Byte count{};
};

struct Board {
    std::array<Piece, 64> pieces{}; // core insertion order
    std::array<Byte, 64> cells{};   // slot + 1, zero for empty
    Byte count{};
    Side actor{};
    Result result{};
    std::array<Side, 2> defeated{};
    Byte defeats{}, passes{};
    bool cooldowns_disabled{};
    std::uint32_t turn{}, next_id{}, sequence{};
    History last{};
    std::array<Mortar, 8> mortars{};
    Byte mortar_count{};
    Choice choice{};
    std::array<std::int64_t, 3> streams{};

    const Piece *at(Square sq) const {
        const Byte index = cells[sq];
        return index ? &pieces[index - 1] : nullptr;
    }

    const Piece *find(Id id) const {
        for (int i = 0; i < count; ++i) if (pieces[i].id == id) return &pieces[i];
        return nullptr;
    }
};

// A move has exactly [to] as its path. An ability has []. The boundary
// rejects all other paths. Multi-step pieces are outside this slice.
struct Action {
    Id id;
    Square from, to;
    Side side;
    Kind kind;
    bool operator==(const Action &a) const {
        return id == a.id && from == a.from && to == a.to && side == a.side && kind == a.kind;
    }
};

static_assert(std::is_trivially_copyable_v<Board> && std::is_trivially_copyable_v<Action>);
using Actions = std::vector<Action>;
void generate(const Board &board, Actions &out);
bool has_action(const Board &board);
bool legal(const Board &board, Action submitted);
Byte raise_targets(const Board &board, Square death, std::array<Square, 9> &out);
} // namespace dupre
