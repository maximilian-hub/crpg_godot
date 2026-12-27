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
enum class Type : Byte { pawn, bone, knight, bishop, rook, queen, classic, cannon, necromancer, arakne, quarterly, slime, slime_pawn, wraith, minotaur };
enum class Kind : Byte { move, ability };
enum class Result : Byte { ongoing, white, black, draw };
enum class Prompt : Byte { none, promotion, raise_dead, grant, split, release };
constexpr bool king(Type t) {
    return t == Type::classic || t == Type::cannon || t == Type::necromancer || t == Type::arakne || t == Type::quarterly || t == Type::slime || t == Type::wraith || t == Type::minotaur;
}
constexpr std::array<Type, 4> promotions{Type::queen, Type::rook, Type::bishop, Type::knight};

constexpr std::array<Type, 4> grant_options{Type::pawn, Type::knight, Type::bishop, Type::rook};

struct Piece {
    Id id{};
    Type type{};
    Side side{};
    Square at{};
    Byte max_hp{}, hp{}, power{}, stun_timer{}, cooldown{}, scheduled{};
    // Preserve grant order, including redundant native movement. The core
    // appends each type at most once and retains duplicate legal routes.
    std::array<Type,4> grants{};
    // Four movement grants need a count from zero to four. Store it with
    // the flags so adding Wraith state doesn't grow every search node.
    Byte grant_count : 3;
    bool moved : 1, stunned : 1, reset_pending : 1, initial_pending : 1;
    Piece() : grant_count(0), moved(false), stunned(false), reset_pending(false), initial_pending(false) {}
    bool granted(Type t) const {
        for (int i = 0; i < grant_count; ++i) if (grants[i] == t) return true;
        return false;
    }
};

// A swallowed unit keeps its old square and identity, but is not an
// occupant and must not tick down stuns. At most one carrier per side.
struct Cargo {
    Piece piece{};
    Byte turns{};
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

// Each side has at most one Wraith King. Keep its ID even without any
// active pursuits. Mixed positions can interleave mortars and Wraiths.
struct Wraith {
    std::uint32_t due{};
    Id id{}, target{};
    Square at{};
    Side owner{};
    Byte mortars_before{};
};

struct Pursuit {
    std::array<Id, 2> sources{};
    std::array<Wraith, 4> shots{}; // summon order, two per source
    Byte count{};
    std::array<Id, 64> marks{};    // zero for an unmarked square
    std::uint64_t black_marks{};

    bool present() const { return sources[0] || sources[1]; }
    Id source(Side side) const { return sources[static_cast<int>(side)]; }

    const Wraith *replacement(Side side) const {
        const Wraith *oldest = nullptr;
        for (int i = 0; i < count; ++i) if (shots[i].owner == side) {
            if (oldest) return oldest;
            oldest = &shots[i];
        }
        return nullptr;
    }

    // At capacity the oldest shot is about to be replaced. Only the
    // newer shot blocks its target. Stored targets still consume a slot.
    Id protected_target(Side side) const {
        for (int i = count; i > 0; --i)
            if (shots[i-1].owner == side) return shots[i-1].target;
        return 0;
    }
};

// Queue only the cause. Available squares can change at every answer.
enum class Priority : Byte { own_raise = 0, opposing_raise = 1, split = 90, rage = 100 };
struct Reaction {
    std::uint32_t sequence{};
    Id caller{};
    Square event = absent;
    Priority priority{};
    bool precedes(const Reaction &other) const {
        return priority == other.priority ? sequence < other.sequence : priority > other.priority;
    }
    const char *name() const {
        return priority == Priority::rage ? "retaliating_rage" :
               priority == Priority::split ? "split" : "raise_dead";
    }
    Prompt kind() const {
        if (priority == Priority::rage) return Prompt::none;
        return priority == Priority::split ? Prompt::split : Prompt::raise_dead;
    }
};

// Passing starts a fresh action context. A prompt inside the pass loop
// finishes the old action before the passing side takes over. A prompt
// that interrupts normal completion must instead resume that completion.
enum class Phase : Byte { primary, pursuit, entry, pass_pursuit, pass_entry };

constexpr bool switched_turn(Phase p) { return p == Phase::entry || p == Phase::pass_entry; }
constexpr bool interrupted_completion(Phase p) { return p == Phase::entry || p == Phase::pursuit; }

struct Choice {
    Prompt kind{};
    Id caller{}, primary{}, recipient{};
    Side owner{}, actor{};
    std::uint32_t sequence{};
    Phase phase{};
    bool promoted{};
    bool switched() const { return switched_turn(phase); }
    Square event = absent;
    Byte remaining = 1;
    Square previous = absent;
    bool released{}; // promotion after voluntary or forced release
    // Promotion always offers the four ordered types in promotions.
    std::array<Square, 9> targets{};
    Byte count{};
};

struct Board {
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
    Pursuit pursuit{};
    // Eight covers one full 2x2 impact with two Necromancers.
    // Larger simultaneous batches must reject the whole search on overflow.
    std::array<Reaction, 8> queue{};
    Byte queued{};
    Choice choice{};
    std::array<Cargo, 2> stored{};
    Cargo &cargo(Side side) { return stored[static_cast<int>(side)]; }
    const Cargo &cargo(Side side) const { return stored[static_cast<int>(side)]; }
    std::array<std::int64_t, 3> streams{};
    std::array<Piece, 64> pieces{}; // core insertion order

    const Piece *at(Square sq) const {
        const Byte index = cells[sq];
        return index ? &pieces[index - 1] : nullptr;
    }

    const Piece *find(Id id) const {
        for (int i = 0; i < count; ++i) if (pieces[i].id == id) return &pieces[i];
        return nullptr;
    }
};

// Skitter can return to the origin or share its final square with a
// different route, including castling. The first landing is part of identity.
struct Action {
    Id id;
    Square from, to;
    Side side;
    Kind kind;
    Square via = absent;
    bool operator==(const Action &a) const {
        return id == a.id && from == a.from && to == a.to && side == a.side && kind == a.kind && via == a.via;
    }
};

static_assert(std::is_trivially_copyable_v<Board> && std::is_trivially_copyable_v<Action>);
using Actions = std::vector<Action>;

// Scan a cardinal lane from the Minotaur. The first blocker can
// be an ally. An unobstructed lane ends at the edge of the board.
inline Square charge_target(const Board &b, Square from, int dr, int dc) {
    int r = row(from)+dr, c = col(from)+dc, empty = 0;
    while (inside(r,c) && !b.at(square(r,c))) {
        ++empty;
        r += dr;
        c += dc;
    }
    if (empty < 2) return absent;
    return inside(r,c) ? square(r,c) : square(r-dr,c-dc);
}

// The lane must already be legal. Against a durable piece stop one
// square short even when this particular attack would kill it.
inline Square charge_landing(const Board &b, Action a) {
    const Piece *target = b.at(a.to);
    if (!target || target->max_hp <= 1) return a.to;
    auto toward = [](int x,int y) { return x+(x<y)-(x>y); };
    return square(toward(row(a.to),row(a.from)),toward(col(a.to),col(a.from)));
}
void generate(const Board &board, Actions &out);
bool en_passant(const Board &b, const Piece &p, Square to);
bool has_action(const Board &board);
bool legal(const Board &board, Action submitted);
Byte vacancies(const Board &board, Square at, std::array<Square, 9> &out);
Byte raise_targets(const Board &board, Square death, std::array<Square, 9> &out);
} // namespace dupre
