#include <cstring>
#if defined(DUPRE_CHECK_GENERATED)
#include "memo.hpp"
#endif
#include "resolve.hpp"
#include <algorithm>
#include <cstdlib>
#include <stdexcept>
#include <utility>

namespace dupre {
namespace {
struct Unsupported {};

Side other(Side side) { return side == Side::white ? Side::black : Side::white; }
bool last_rank(const Piece &p) { return row(p.at) == (p.side == Side::white ? 0 : 7); }

Targets area(Square anchor) {
    const int x = row(anchor), y = col(anchor);
    return {{anchor, square(x, y + 1), square(x + 1, y), square(x + 1, y + 1)}, 4};
}

bool valid(const Board &b, const Command &cmd) {
    if (cmd.answer == Prompt::none) return legal(b, cmd.action);
    const auto &ch = b.choice;
    if (ch.kind != cmd.answer || b.result != Result::ongoing) return false;
    if (ch.kind == Prompt::grant)
        return std::find(grant_options.begin(), grant_options.end(), cmd.selection) != grant_options.end();
    if (ch.kind == Prompt::promotion)
        return std::find(promotions.begin(), promotions.end(), cmd.selection) != promotions.end();
    return std::find(ch.targets.begin(), ch.targets.begin() + ch.count, cmd.target) != ch.targets.begin() + ch.count;
}

// Search just the marked squares, backwards from the target. Each edge
// entering a mark saves one activation, never a step. Resolve equal tails
// in board coordinate order, regardless of who created the marks or when.
int distance(Square a, Square b) {
    return std::max(std::abs(row(a)-row(b)), std::abs(col(a)-col(b)));
}

Square next_square(const Pursuit &p, Square from, Square target) {
    using Cost = std::pair<int,int>;
    const int direct = distance(from,target);
    Square waypoint = target;
    if (direct > 1) {
        std::array<Cost,64> tail;
        std::array<Square,64> pending;
        int n = 0;
        for (Square s = 0; s < 64; ++s) if (p.marks[s] && s != from && s != target) {
            const int d = distance(s,target);
            tail[s] = {d,d};
            pending[n++] = s;
        }
        Cost best{direct,direct};
        while (n) {
            int i = 0;
            for (int j = 1; j < n; ++j) {
                const Square a = pending[i], c = pending[j];
                if (tail[c] < tail[a] || (tail[c] == tail[a] && c < a)) i = j;
            }
            const Square mark = pending[i];
            if (tail[mark] >= best) break;
            pending[i] = pending[--n];
            auto via = [&](Square s) {
                const int steps = distance(s,mark);
                return Cost{steps - 1 + tail[mark].first, steps + tail[mark].second};
            };
            const Cost candidate = via(from);
            if (candidate < best) {
                best = candidate;
                waypoint = mark;
            }
            for (int j = 0; j < n; ++j) {
                const Square s = pending[j];
                tail[s] = std::min(tail[s],via(s));
            }
        }
    }
    auto step = [](int a, int b) { return a + (a < b) - (a > b); };
    return square(step(row(from),row(waypoint)), step(col(from),col(waypoint)));
}

struct Resolver {
    Board &b;
    const IdSupply &ids;
    Events *events;
    Side action_owner{}; // unchanged by a turn-entry impact

    enum class Identity { piece, entity, effect };
    Id allocate(Identity kind = Identity::piece) {
        const auto offset = b.next_id - ids.first;
        if (offset >= ids.pairs || b.next_id >= 0x7fffffff) throw Unsupported{};
        ++b.next_id;
        if (kind == Identity::effect) {
            if (!ids.effects) throw Unsupported{};
            return static_cast<Id>(ids.effects + offset);
        }
        return static_cast<Id>(ids.base + 2 * offset + (kind == Identity::entity));
    }

    Piece &piece(Square sq) {
        if (sq >= 64 || !b.cells[sq]) throw std::logic_error("missing occupant");
        return b.pieces[b.cells[sq] - 1];
    }

    void move(Square from, Square to) {
        if (b.at(to)) throw std::logic_error("occupied landing");
        auto &p = piece(from);
        p.at = to;
        p.moved = true;
        b.cells[to] = b.cells[from];
        b.cells[from] = 0;
    }

    // Erasure changes later slots. Never retain references into the array
    // across a removal. Keep survivor order for turn-entry event ordering.
    void remove(Square sq) {
        if (!b.cells[sq]) throw std::logic_error("missing removal");
        const int slot = b.cells[sq] - 1;
        b.cells[sq] = 0;
        --b.count;
        for (int i = slot; i < b.count; ++i) {
            b.pieces[i] = b.pieces[i + 1];
            b.cells[b.pieces[i].at] = i + 1;
        }
        b.pieces[b.count] = {};
    }

    Piece &add(Type type, Side side, Square sq) {
        if (b.count == 64 || b.at(sq)) throw std::logic_error("invalid spawn");
        auto &p = b.pieces[b.count];
        p = {};
        p.id = allocate();
        p.type = type;
        p.side = side;
        p.at = sq;
        p.hp = p.max_hp = p.power = 1;
        b.cells[sq] = ++b.count;
        return p;
    }

    void event(const char *kind, std::initializer_list<Field> data) {
        events->push_back({kind, data});
    }

    std::uint32_t next_sequence() {
        if (b.sequence >= 0x7fffffff) throw Unsupported{};
        return ++b.sequence;
    }

    void enqueue(const Piece &p, Square at, Priority priority) {
        if (b.queued == b.queue.size()) throw Unsupported{};
        b.queue[b.queued++] = {next_sequence(), p.id, at, priority};
    }

    void queue_split(const Piece &p) {
        enqueue(p, p.at, Priority::split);
        if (events) event("reaction_queued", {{"piece_id", Name{p.id}}, {"action_type", "split"},
            {"event_coordinate", Point{p.at}}, {"sequence", b.sequence}});
    }

    void prepare_slime(Choice ch) {
        const bool split = ch.kind == Prompt::split;
        const char *name = split ? "split" : "engulf_release";
        ch.count = vacancies(b, ch.event, ch.targets);
        if (!ch.count) {
            if (split) reaction_finished(ch, false);
            return;
        }
        if (!split) ch.sequence = next_sequence();
        if (split && ch.previous == absent) ch.remaining = std::min(2, int(ch.count));
        b.choice = ch;
        if (events) {
            const Targets options{ch.targets, ch.count};
            event("reaction_selection_preparing", {{"piece_id", Name{ch.caller}}, {"action_type", name},
                {"targets", options}, {"sequence", ch.sequence}});
            event("reaction_selection_requested", {{"piece_id", Name{ch.caller}}, {"action_type", name},
                {"targets", options}, {"sequence", ch.sequence}});
        }
    }

    void force_release() {
        const auto &cargo = b.cargo(b.actor);
        if (!cargo.piece.id || cargo.turns) return;
        for (int i = 0; i < b.count; ++i) {
            const auto &p = b.pieces[i];
            if (p.type != Type::slime || p.side != b.actor) continue;
            Choice ch;
            ch.kind = Prompt::release;
            ch.caller = ch.primary = p.id;
            ch.owner = ch.actor = p.side;
            ch.event = p.at;
            prepare_slime(ch);
            return;
        }
        throw Unsupported{};
    }

    void engulf(Action a) {
        Cargo &cargo = b.cargo(a.side);
        cargo = {piece(a.to), 2};
        remove(a.to);
        move(a.from, a.to);
        if (events) {
            event("piece_engulfed", {{"piece_id", Name{a.id}}, {"target_piece_id", Name{cargo.piece.id}},
                {"from", Point{a.from}}, {"to", Point{a.to}}, {"snapshot", cargo.piece}});
            event("engulf_timer_changed", {{"piece_id", Name{a.id}}, {"turns", 2}});
        }
        contact(a.id,a.to);
        if (b.at(a.to)) schedule(piece(a.to));
        else if (events) event(b.cooldowns_disabled ? "cooldown_ready" : "cooldown_scheduled", {{"piece_id", Name{a.id}}});
    }

    // Reinsert the original piece at the end of core order. It keeps
    // its ID and grants, so do not consume an ID as a summon would.
    void release(Id source, Square to) {
        Cargo &cargo = b.cargo(b.actor);
        const Piece stored = cargo.piece;
        if (!stored.id || b.find(stored.id) || b.count == 64 || b.at(to)) throw Unsupported{};
        cargo = {};
        auto &p = b.pieces[b.count];
        p = stored;
        p.at = to;
        b.cells[to] = ++b.count;
        if (events) event("piece_released", {{"piece_id", Name{p.id}}, {"piece_type", p.type},
            {"color", p.side}, {"coordinate", Point{to}}, {"source_piece_id", Name{source}},
            {"snapshot", stored}});
    }

    void after_release(Square to, Id primary) {
        contact(piece(to).id,to);
        if (!b.at(to)) return;
        const Piece &p = piece(to);
        if (!last_rank(p)) return;
        if (p.type == Type::bone || p.type == Type::slime_pawn) destroy(to);
        else if (p.type == Type::pawn) {
            auto &ch = b.choice;
            ch.kind = Prompt::promotion;
            ch.caller = p.id;
            ch.primary = primary;
            ch.owner = p.side;
            ch.actor = b.actor;
            ch.released = true;
            if (events) event("choice_requested", {{"kind", "promotion"}, {"piece_id", Name{p.id}},
                {"options", PromotionOptions{}}});
        }
    }

    void slime_choice(Choice ch, Square target) {
        const bool split = ch.kind == Prompt::split;
        auto selection = [&](const char *kind) {
            if (events) event(kind, {{"piece_id", Name{ch.caller}},
                {"action_type", split ? "split" : "engulf_release"}, {"target", Point{target}},
                {"sequence", ch.sequence}});
        };
        selection("reaction_selection_committed");
        if (split) summon(ch.owner, target, 0, Type::slime_pawn);
        else release(ch.caller, target);
        selection("reaction_selection_resolved");
        if (split && ch.remaining > 1) {
            --ch.remaining;
            ch.previous = target;
            // Recompute even on the terminal rank. A pawn destroyed on
            // creation can leave the same square open for the second pick.
            prepare_slime(ch);
            return;
        }
        reaction_finished(ch, true);
        if (!split) after_release(target, ch.caller);
    }

    void queue_raise(const Piece &victim) {
        if (b.defeats || (victim.type != Type::knight && victim.type != Type::bishop &&
                          victim.type != Type::rook && victim.type != Type::queen)) return;
        for (int i = 0; i < b.count; ++i) {
            const auto &p = b.pieces[i];
            if (p.type != Type::necromancer || !p.hp) continue;
            enqueue(p, victim.at, p.side == action_owner ? Priority::own_raise : Priority::opposing_raise);
            if (events) event("reaction_queued", {{"piece_id", Name{p.id}}, {"victim_id", Name{victim.id}},
                {"action_type", "raise_dead"}, {"event_coordinate", Point{victim.at}}, {"sequence", b.sequence}});
        }
    }

    void mark(Side owner, Square at, Id entity = 0) {
        auto &p = b.pursuit;
        if (!p.source(owner)) return;
        const bool refresh = p.marks[at] != 0;
        if (!refresh) p.marks[at] = allocate(Identity::effect);
        const auto mask = std::uint64_t{1} << at;
        if (owner == Side::black) p.black_marks |= mask;
        else p.black_marks &= ~mask;
        if (events) event(refresh ? "tile_effect_refreshed" : "tile_effect_added",
            {{"effect_id", Name{p.marks[at]}}, {"type_id", "cursed_mark"}, {"coordinate", Point{at}},
             {"owner_color", owner}, {"source_piece_id", Name{p.source(owner)}},
             {"spawn_reason", entity ? "wraith_projectile_capture" : "allied_capture"}, {"entity_id", Name{entity}}});
    }

    Side mark_owner(Square at) const {
        return (b.pursuit.black_marks >> at) & 1 ? Side::black : Side::white;
    }

    bool consume(Square at) {
        auto &p = b.pursuit;
        if (!p.marks[at]) return false;
        if (events) event("tile_effect_removed", {{"effect_id", Name{p.marks[at]}}, {"type_id", "cursed_mark"},
            {"coordinate", Point{at}}, {"source_piece_id", Name{p.source(mark_owner(at))}}});
        p.marks[at] = 0;
        p.black_marks &= ~(std::uint64_t{1} << at);
        return true;
    }

    void dismiss(int index, const char *reason) {
        auto &p = b.pursuit;
        if (events) event("autonomous_entity_removed", {{"entity_id", Name{p.shots[index].id}}, {"reason", reason}});
        --p.count;
        for (int i = index; i < p.count; ++i) p.shots[i] = p.shots[i+1];
        p.shots[p.count] = {};
    }

    void lost(const Piece &victim) {
        auto &p = b.pursuit;
        if (victim.type == Type::wraith) {
            // IDs are interned in input order, then allocated monotonically.
            // Source death emits removals in that order, not square order.
            std::array<Square,64> removed;
            int n = 0;
            for (Square s = 0; s < 64; ++s)
                if (p.marks[s] && mark_owner(s) == victim.side) removed[n++] = s;
            if (events) std::sort(removed.begin(),removed.begin()+n,
                [&](Square a, Square c) { return p.marks[a] < p.marks[c]; });
            for (int i = 0; i < n; ++i) consume(removed[i]);
            p.sources[static_cast<int>(victim.side)] = 0;
        }
        const Id held = victim.type == Type::slime ? b.cargo(victim.side).piece.id : 0;
        for (int i = 0; i < p.count;) {
            const auto &w = p.shots[i];
            if (victim.type == Type::wraith && w.owner == victim.side) dismiss(i,"source_destroyed");
            else if (w.target == victim.id || w.target == held) dismiss(i,"target_destroyed");
            else ++i;
        }
    }

    std::uint32_t next_due() const {
        if (b.turn > 0x7ffffffc) throw Unsupported{};
        return b.turn + 3;
    }

    void pursue(Action a) {
        auto &p = b.pursuit;
        if (const Wraith *oldest = p.replacement(a.side))
            dismiss(static_cast<int>(oldest-p.shots.data()),"replaced");
        if (p.count == p.shots.size()) throw Unsupported{};
        auto &w = p.shots[p.count++];
        w = {next_due(), allocate(Identity::entity), piece(a.to).id, a.from, a.side, b.mortar_count};
        if (events) event("autonomous_entity_added", {{"entity_id", Name{w.id}}, {"type_id", "wraith"},
            {"coordinate", Point{w.at}}, {"owner_color", w.owner}, {"source_piece_id", Name{a.id}},
            {"target_piece_id", Name{w.target}}, {"next_move_turn", w.due}});
    }

    void hit(int index) {
        // A lethal hit removes the pursuit (and possibly others) inside
        // destroy(). Keep a copy for attribution after array compaction.
        const Wraith w = b.pursuit.shots[index];
        damage(w.at,1);
        if (b.at(w.at)) dismiss(index,"reached_target");
        else mark(w.owner,w.at,w.id);
    }

    void contact(Id mover, Square at) {
        const auto &p = b.pursuit;
        for (int i = 0; i < p.count; ++i) if (p.shots[i].target == mover && p.shots[i].at == at) {
            hit(i);
            return; // unique target across the two armies
        }
    }

    void advance_wraiths(Side owner) {
        auto &p = b.pursuit;
        for (int i = 0; i < p.count && !b.defeats;) {
            auto &w = p.shots[i];
            if (w.owner != owner || w.due > b.turn) { ++i; continue; }
            const Piece *target = b.find(w.target);
            if (!target) {
                if (b.cargo(other(owner)).piece.id != w.target) throw Unsupported{};
                ++i; // stored targets retain their original deadline
                continue;
            }
            w.due = next_due();
            for (;;) {
                const Square from = w.at;
                w.at = next_square(p,from,target->at);
                if (events && from != w.at) event("autonomous_entity_moved",
                    {{"entity_id", Name{w.id}}, {"from", Point{from}}, {"to", Point{w.at}}});
                if (w.at == target->at) {
                    hit(i);
                    break; // next shot now occupies this index
                }
                if (!consume(w.at)) { ++i; break; }
            }
        }
    }

    void destroy(Square sq, bool announce = true) {
        const Piece victim = piece(sq);
        if (king(victim.type)) {
            if (b.defeats == 2) throw Unsupported{};
            b.defeated[b.defeats++] = victim.side;
        }
        queue_raise(victim);
        if (b.pursuit.present()) lost(victim);
        if (victim.type == Type::slime) b.cargo(victim.side) = {};
        remove(sq);
        if (events && announce)
            event("piece_destroyed", {{"piece_id", Name{victim.id}}, {"coordinate", Point{sq}}});
    }

    void damage(Square sq, int amount) {
        if (!amount) return;
        Piece &victim = piece(sq);
        const int remaining = victim.hp - amount;
        if (events) event("piece_damaged", {{"piece_id", Name{victim.id}}, {"amount", amount},
            {"current_hp", remaining}, {"max_hp", int(victim.max_hp)}});
        if (remaining <= 0) destroy(sq);
        else {
            victim.hp = static_cast<Byte>(remaining);
            if (victim.type == Type::slime && !b.defeats) queue_split(victim);
            if (victim.type == Type::minotaur && !victim.stunned && !b.defeats) {
                enqueue(victim,victim.at,Priority::rage);
                if (events) event("reaction_queued", {{"piece_id", Name{victim.id}},
                    {"action_type", "retaliating_rage"}, {"event_coordinate", nullptr},
                    {"sequence", b.sequence}});
            }
        }
    }

    void landed(Id id, Square from, Square to) {
        if (events) event("piece_landed", {{"piece_id", Name{id}}, {"from", Point{from}}, {"to", Point{to}}});
    }

    void capture(Action a, Square captured) {
        const Id victim = piece(captured).id;
        destroy(captured, false);
        move(a.from, a.to);
        if (events) {
            event("piece_captured", {{"attacker_id", Name{a.id}}, {"defender_id", Name{victim}},
                {"from", Point{a.from}}, {"to", Point{a.to}}, {"captured_at", Point{captured}}});
            event("piece_destroyed", {{"piece_id", Name{victim}}, {"coordinate", Point{captured}}});
        }
        landed(a.id, a.from, a.to);
        mark(a.side,captured);
    }

    void charge(Action a) {
        const auto to = charge_landing(b,a);
        const bool empty = !b.at(a.to);
        if (!empty && to == a.to) {
            capture(a,a.to);
        } else {
            move(a.from,to);
            if (events) event("piece_moved", {{"piece_id", Name{a.id}}, {"from", Point{a.from}}, {"to", Point{to}}});
            landed(a.id,a.from,to);
            if (empty) {
                auto &mover = piece(to);
                mover.stunned = true;
                mover.stun_timer = 2;
                if (events) event("piece_stunned", {{"piece_id", Name{a.id}}, {"duration", 2}});
            } else damage(a.to,2);
        }
        contact(a.id,to);
        // The core schedules the ability on the original piece even
        // after it dies on arrival. Never touch a recycled board slot.
        if (b.at(to)) schedule(piece(to));
        else if (events) event(b.cooldowns_disabled ? "cooldown_ready" : "cooldown_scheduled",
                               {{"piece_id", Name{a.id}}});
    }

    void movement(Action a) {
        const Piece mover = piece(a.from);
        const Piece *target = b.at(a.to);
        const bool passant = en_passant(b,mover,a.to);
        if (a.via != absent) {
            move(a.from, a.via);
            if (events) event("piece_moved", {{"piece_id", Name{a.id}}, {"from", Point{a.from}}, {"to", Point{a.via}}});
            landed(a.id, a.from, a.via);
            contact(a.id,a.via);
            if (!b.at(a.via)) {
                b.last = {a.id, mover.type, a.side, a.from, a.via};
                return;
            }
            if (events) event("skitter_step_started", {{"piece_id", Name{a.id}}, {"from", Point{a.via}}, {"to", Point{a.to}}});
            move(a.via, a.to);
            if (events) event("piece_moved", {{"piece_id", Name{a.id}}, {"from", Point{a.via}}, {"to", Point{a.to}}});
            landed(a.id, a.via, a.to);
        } else if (king(mover.type) && std::abs(col(a.from) - col(a.to)) == 2) {
            const bool right = col(a.to) > col(a.from);
            const Square start = square(row(a.from), right ? 7 : 0);
            const Square end = square(row(a.from), right ? 5 : 3);
            const Id rook = piece(start).id;
            move(a.from, a.to);
            move(start, end);
            if (events) event("pieces_castled", {{"king_id", Name{a.id}}, {"rook_id", Name{rook}},
                {"king_from", Point{a.from}}, {"king_to", Point{a.to}}, {"rook_from", Point{start}}, {"rook_to", Point{end}}});
            landed(rook, start, end);
            landed(a.id, a.from, a.to);
            contact(rook,end);
        } else if (passant || (target && target->hp <= mover.power)) {
            const Square captured = passant ? square(row(a.from), col(a.to)) : a.to;
            capture(a,captured);
        } else if (target) {
            damage(a.to, mover.power);
        } else {
            move(a.from, a.to);
            if (events) event("piece_moved", {{"piece_id", Name{a.id}}, {"from", Point{a.from}}, {"to", Point{a.to}}});
            landed(a.id, a.from, a.to);
        }
        if (b.pursuit.count && b.at(a.to) && b.at(a.to)->id == a.id) contact(a.id,a.to);
        // The recorded target can be different from the final square.
        b.last = {a.id, mover.type, a.side, a.from, a.to};
        if (mover.type != Type::pawn && mover.type != Type::bone && mover.type != Type::slime_pawn) return;
        const Piece *pawn = b.find(a.id);
        if (!pawn || !last_rank(*pawn)) return;
        if (mover.type == Type::bone || mover.type == Type::slime_pawn) {
            destroy(pawn->at);
        } else if (!b.defeats) {
            b.choice.kind = Prompt::promotion;
            b.choice.owner = b.choice.actor = a.side;
            b.choice.caller = a.id;
            if (events) event("choice_requested", {{"kind", "promotion"}, {"piece_id", Name{a.id}},
                {"options", PromotionOptions{}}});
        }
    }

    void promote(const Choice &ch, Type type) {
        const Piece *pawn = b.find(ch.caller);
        if (!pawn || pawn->type != Type::pawn) throw Unsupported{};
        const Square at = pawn->at;
        remove(at);
        const auto &replacement = add(type, ch.owner, at);
        for (int i = 0; i < b.pursuit.count; ++i)
            if (b.pursuit.shots[i].target == ch.caller) b.pursuit.shots[i].target = replacement.id;
        if (events) event("piece_promoted", {{"old_piece_id", Name{ch.caller}},
            {"new_piece_id", Name{replacement.id}}, {"piece_type", type}, {"coordinate", Point{at}}});
    }

    bool battle() {
        if (!b.defeats) return false;
        b.choice = {};
        b.queued = 0;
        b.result = b.defeats == 2 ? Result::draw :
                   (b.defeated[0] == Side::white ? Result::black : Result::white);
        if (events) event("battle_finished", {{"result", b.result == Result::draw ? "draw" :
                                               b.result == Result::black ? "black" : "white"}});
        return true;
    }

    void advance_cooldown(Piece &p) {
        if (b.cooldowns_disabled) {
            p.cooldown = 0;
            p.reset_pending = p.initial_pending = false;
            if (events) event("cooldown_ready", {{"piece_id", Name{p.id}}});
        } else if (p.reset_pending) {
            p.reset_pending = p.initial_pending = false;
            p.cooldown = p.type == Type::cannon ? (p.scheduled ? p.scheduled : 4) :
                         p.type == Type::minotaur ? 4 :
                         p.type == Type::slime ? 3 :
                         (p.type == Type::necromancer || p.type == Type::quarterly ? 2 : (p.type == Type::arakne ? 1 : 0));
            if (events) event("cooldown_changed", {{"piece_id", Name{p.id}}, {"value", int(p.cooldown)}});
        } else if (p.initial_pending) {
            p.initial_pending = false;
        } else if (p.cooldown && p.type != Type::classic) {
            --p.cooldown;
            if (events) event(p.cooldown ? "cooldown_changed" : "cooldown_ready",
                              {{"piece_id", Name{p.id}}, {"value", int(p.cooldown)}});
        }
    }

    void switch_turn() {
        b.actor = other(b.actor);
        if (b.actor == Side::white && ++b.turn > 0x7fffffff) throw Unsupported{};
        if (events) event("turn_changed", {{"color", b.actor}, {"global_turn_number", b.turn}});
        for (int i = 0; i < b.count; ++i) {
            auto &p = b.pieces[i];
            if (p.side != b.actor) continue;
            if (p.stunned && p.stun_timer && !--p.stun_timer) {
                p.stunned = false;
                if (events) event("piece_recovered", {{"piece_id", Name{p.id}}});
            }
            if (king(p.type) && (p.type != Type::classic || p.initial_pending))
                advance_cooldown(p);
            if (p.type == Type::slime && b.cargo(p.side).turns) {
                const int left = --b.cargo(p.side).turns;
                if (events) event("engulf_timer_changed", {{"piece_id", Name{p.id}}, {"turns", left}});
            }
        }
    }

    void finish(Side actor, Id primary, Phase phase, bool promoted) {
        // A pursuit reaction pauses before the switch. A mortar reaction
        // pauses after it. Both resume once the last answer has been given.
        bool switched = switched_turn(phase);
        bool interrupted = interrupted_completion(phase);
        // The pass counter can already be positive on resuming a prompt.
        // This flag describes only the current invocation of the pass loop.
        bool passing = false;
        if (phase == Phase::primary && b.pursuit.count) {
            advance_wraiths(actor);
            if (battle()) return;
            if (b.queued) {
                prepare_reaction(primary,actor,Phase::pursuit,promoted);
                if (b.result != Result::ongoing || b.choice.kind != Prompt::none) return;
                // An automatic reaction drains immediately, before the
                // core restarts completion with its interrupt flag cleared.
                interrupted = false;
            }
        }
        for (;;) {
            if (!switched) {
                switch_turn();
                impact();
                if (battle()) return;
                if (b.queued) {
                    if (passing) {
                        prepare_reaction(0,action_owner,Phase::pass_entry,false);
                        // The core falls out of the pass loop after a
                        // terminal automatic response at turn entry.
                        if (b.result != Result::ongoing) { b.passes = 0; return; }
                        if (b.choice.kind != Prompt::none) {
                            if (events) event("action_finished", {{"color", actor}});
                            return;
                        }
                    } else {
                        prepare_reaction(primary,actor,Phase::entry,promoted);
                        if (b.result != Result::ongoing || b.choice.kind != Prompt::none) return;
                        interrupted = false;
                    }
                }
            }
            // The core checks forced release once, before its pass loop.
            if (!passing) {
                force_release();
                if (b.choice.kind != Prompt::none) return;
            }
            switched = false;
            if (has_action(b)) break;
            interrupted = false; // A forced pass replaces the action context.
            ++b.passes;
            if (events) event("turn_passed", {{"color", b.actor}, {"count", int(b.passes)}});
            if (b.passes >= 6) {
                b.result = Result::draw;
                if (events) event("battle_finished", {{"result", "draw"}});
                return;
            }
            passing = true;
            action_owner = b.actor;
            if (b.pursuit.count) {
                advance_wraiths(b.actor);
                if (battle()) return;
                if (b.queued) {
                    // A pass starts a new action context. Finish the prior
                    // action now, then resume the passing side after its prompt.
                    prepare_reaction(0,b.actor,Phase::pass_pursuit,false);
                    // Mirror the core's unconditional switch after a
                    // pass pursuit drains. In the pass_end fixture Rage
                    // has already won, so the core reports it twice.
                    // Retire this exception with the shared rules fix.
                    if (b.choice.kind != Prompt::none) {
                        if (events) event("action_finished", {{"color", actor}});
                        return;
                    }
                }
            }
        }
        b.passes = 0;
        if (events) event("action_finished", {{"color", actor}});
        // Godot's interrupted completion emits a second finish notification
        // when the queue drains. It does not advance the turn a second time.
        if (events && interrupted) event("action_finished", {{"color", actor}});
    }

    void summon(Side side, Square target, Byte sickness, Type type = Type::bone) {
        auto &pawn = add(type, side, target);
        pawn.stunned = sickness != 0;
        pawn.stun_timer = sickness;
        if (events) {
            event("piece_summoned", {{"piece_id", Name{pawn.id}}, {"piece_type", pawn.type},
                {"color", side}, {"coordinate", Point{target}}});
            if (sickness) event("piece_stunned", {{"piece_id", Name{pawn.id}},
                {"duration", int(sickness)}, {"reason", "summoning_sickness"}});
        }
        if (last_rank(pawn)) destroy(target);
    }

    void reaction_finished(const Choice &ch, bool resolved) {
        if (events) event("reaction_finished", {{"piece_id", Name{ch.caller}},
            {"action_type", ch.kind == Prompt::split ? "split" :
                ch.kind == Prompt::release ? "engulf_release" : "raise_dead"},
            {"event_coordinate", Point{ch.event}}, {"sequence", ch.sequence}, {"resolved", resolved}});
    }

    void rage(const Reaction &next) {
        const auto *caller = b.find(next.caller);
        if (!caller || !caller->hp) {
            if (events) event("reaction_finished", {{"piece_id", Name{next.caller}},
                {"action_type", next.name()}, {"event_coordinate", Point{next.event}},
                {"sequence", next.sequence}, {"resolved", false}});
            return;
        }
        const bool active = caller->type == Type::minotaur && !caller->stunned;
        if (active) {
            if (events) event("automatic_reaction_started", {{"piece_id", Name{next.caller}},
                {"action_type", next.name()}, {"sequence", next.sequence}});
            // Damage can remove a piece and shift all later slots.
            const Square center = caller->at;
            Targets affected{};
            for (int r = row(center)-1; r <= row(center)+1; ++r)
                for (int c = col(center)-1; c <= col(center)+1; ++c) {
                    if (!inside(r,c)) continue;
                    const auto at = square(r,c);
                    if (at == center) continue;
                    if (events) affected.data[affected.count++] = at;
                    if (b.at(at)) damage(at,1);
                }
            if (events) event("automatic_reaction_resolved", {{"piece_id", Name{next.caller}},
                {"action_type", next.name()}, {"affected_coordinates", affected}, {"sequence", next.sequence}});
        }
        if (events) event("reaction_finished", {{"piece_id", Name{next.caller}},
            {"action_type", next.name()}, {"event_coordinate", nullptr},
            {"sequence", next.sequence}, {"resolved", active}});
    }

    void prepare_reaction(Id primary, Side actor, Phase phase, bool promoted) {
        // Godot leaves insertion order visible while promotion is pending.
        // Order only when draining, including the tail visible at each prompt.
        while (b.queued) {
            if (b.queued > 1) {
                std::sort(b.queue.begin(), b.queue.begin() + b.queued, [](Reaction a, Reaction other) {
                    return a.precedes(other);
                });
            }
            const Reaction next = b.queue[0];
            --b.queued;
            for (int i = 0; i < b.queued; ++i) b.queue[i] = b.queue[i+1];
            if (next.priority == Priority::rage) {
                rage(next);
                if (battle()) return;
                continue; // new automatic reactions take priority
            }
            Choice ch;
            ch.kind = next.kind();
            ch.caller = next.caller;
            ch.event = next.event;
            ch.sequence = next.sequence;
            const Piece *p = b.find(ch.caller);
            const bool split = ch.kind == Prompt::split;
            if (!p || !p->hp || p->type != (split ? Type::slime : Type::necromancer)) {
                reaction_finished(ch, false);
                continue;
            }
            ch.owner = p->side;
            ch.primary = primary;
            ch.actor = actor;
            ch.phase = phase;
            ch.promoted = promoted;
            if (split) {
                prepare_slime(ch);
                if (b.choice.kind != Prompt::none) return;
                continue;
            }
            ch.count = raise_targets(b, ch.event, ch.targets);
            if (!ch.count) {
                reaction_finished(ch, false);
                continue;
            }
            b.choice = ch;
            if (events) {
                const Targets options{ch.targets, ch.count};
                event("reaction_selection_preparing", {{"piece_id", Name{ch.caller}}, {"action_type", "raise_dead"},
                    {"event_coordinate", Point{ch.event}}, {"targets", options}, {"sequence", ch.sequence}});
                event("reaction_selection_requested", {{"piece_id", Name{ch.caller}}, {"action_type", "raise_dead"},
                    {"targets", options}, {"sequence", ch.sequence}});
            }
            return;
        }
    }

    void raise(const Choice &ch, Square target) {
        auto selection = [&](const char *kind) {
            if (events) event(kind, {{"piece_id", Name{ch.caller}}, {"action_type", "raise_dead"},
                {"target", Point{target}}, {"sequence", ch.sequence}});
        };
        selection("reaction_selection_committed");
        summon(ch.owner, target, ch.owner == ch.actor ? 1 : 2);
        selection("reaction_selection_resolved");
        reaction_finished(ch, true);
    }

    void launch(Piece &p, Square anchor) {
        if (b.mortar_count == b.mortars.size() || b.turn > 0x7ffffffc) throw Unsupported{};
        const auto blast = area(anchor);
        p.scheduled = 3;
        for (int i = 0; i < blast.count; ++i)
            if (const Piece *hit = b.at(blast.data[i]); hit && hit->side != p.side) p.scheduled = 4;
        Mortar &m = b.mortars[b.mortar_count++];
        m = {b.turn + 3, allocate(Identity::entity), anchor, p.side};
        if (events) event("autonomous_entity_added", {{"entity_id", Name{m.id}}, {"type_id", "arc_mortar"},
            {"coordinate", Point{m.anchor}}, {"owner_color", m.owner}, {"landing_turn", m.landing}});
    }

    void impact() {
        int retained = 0;
        for (int i = 0; i < b.mortar_count; ++i) {
            const Mortar m = b.mortars[i];
            if (m.owner != b.actor || m.landing > b.turn) {
                b.mortars[retained++] = m;
                continue;
            }
            for (int j = 0; j < b.pursuit.count; ++j)
                if (b.pursuit.shots[j].mortars_before > retained) --b.pursuit.shots[j].mortars_before;
            const auto blast = area(m.anchor);
            if (events) event("arc_mortar_impact", {{"entity_id", Name{m.id}}, {"affected_coordinates", blast}});
            for (int j = 0; j < blast.count; ++j)
                if (b.at(blast.data[j])) damage(blast.data[j], 1);
            if (events) event("autonomous_entity_removed", {{"entity_id", Name{m.id}}, {"reason", "impact"}});
        }
        while (b.mortar_count > retained) b.mortars[--b.mortar_count] = {};
    }

    void schedule(Piece &p) {
        p.cooldown = 0;
        p.reset_pending = !b.cooldowns_disabled && p.type != Type::wraith;
        if (events) event(p.reset_pending ? "cooldown_scheduled" : "cooldown_ready", {{"piece_id", Name{p.id}}});
    }

    void grant(const Choice &ch, Type type) {
        const Piece *target = b.find(ch.recipient), *caller = b.find(ch.caller);
        if (!caller || !target || caller->type != Type::quarterly || caller == target ||
            target->side != caller->side || caller->side != b.actor) throw Unsupported{};
        auto &p = piece(target->at);
        if (!p.granted(type)) {
            if (p.grant_count == p.grants.size()) throw Unsupported{};
            p.grants[p.grant_count++] = type;
        }
        if (events) {
            event("choice_resolved", {{"kind", "movement_type_grant"}, {"piece_id", Name{caller->id}},
                {"target_piece_id", Name{p.id}}, {"option", type}});
            event("movement_type_granted", {{"piece_id", Name{p.id}}, {"movement_type", type}});
        }
        schedule(piece(caller->at));
    }

    void ability(Action a) {
        const Type type = piece(a.from).type;
        const bool cannon = type == Type::cannon;
        const bool spike = type == Type::arakne;
        if (events) {
            const Piece *victim = b.at(a.to);
            event("ability_committed", {{"piece_id", Name{a.id}},
                {"ability_id", type == Type::slime ? (b.cargo(a.side).piece.id ? "spit_out" : "engulf") :
                    type == Type::minotaur ? "charge" :
                    type == Type::wraith ? "summon_wraith" :
                    type == Type::quarterly ? "stakeholder_pandering" :
                    cannon ? "arc_mortar" : (spike ? "spike_burst" : "summon_bone_pawn")},
                {"target", Point{a.to}}, {"target_piece_id", Name{victim ? victim->id : Id{}}}});
        }
        if (type == Type::minotaur) return charge(a);
        if (type == Type::slime) {
            if (!b.cargo(a.side).piece.id) engulf(a);
            else {
                release(a.id, a.to);
                after_release(a.to, 0);
            }
            return;
        }
        if (type == Type::quarterly) {
            if (b.turn % 4) damage(a.from, 1);
            if (b.defeats) return; // Paid the last hit point. No choice or cooldown.
            auto &ch = b.choice;
            ch.kind = Prompt::grant;
            ch.actor = ch.owner = a.side;
            ch.caller = a.id;
            ch.recipient = piece(a.to).id;
            if (events) event("choice_requested", {{"kind", "movement_type_grant"}, {"piece_id", Name{a.id}},
                {"target_piece_id", Name{ch.recipient}}, {"options", GrantOptions{}}});
            return;
        }
        if (type == Type::wraith) pursue(a);
        else if (cannon) launch(piece(a.from), a.to);
        else if (spike) damage(a.to, 1);
        else summon(a.side, a.to, 0);
        // A casualty may have shifted the caster to a different piece slot.
        schedule(piece(a.from));
    }

    void apply(const Command &cmd) {
        const Phase phase = b.choice.phase;
        const bool promoted = (cmd.answer == Prompt::promotion && !b.choice.released) || b.choice.promoted;
        const Side actor = b.choice.switched() ? b.choice.actor : b.actor;
        action_owner = actor;
        const Id primary = cmd.answer == Prompt::none ?
            (cmd.action.kind == Kind::move ? cmd.action.id : Id{}) : b.choice.primary;
        if (cmd.answer != Prompt::none) {
            const Choice ch = b.choice;
            b.choice = {};
            if (ch.kind == Prompt::promotion) promote(ch, cmd.selection);
            else if (ch.kind == Prompt::grant) grant(ch, cmd.selection);
            else if (ch.kind == Prompt::split || ch.kind == Prompt::release) slime_choice(ch, cmd.target);
            else raise(ch, cmd.target);
        } else {
            if (events) event("action_started", {{"color", actor}});
            b.passes = 0;
            if (cmd.action.kind == Kind::move) movement(cmd.action);
            else ability(cmd.action);
        }
        if (battle() || b.choice.kind != Prompt::none) return;
        if (b.queued) prepare_reaction(primary,actor,phase,promoted);
        if (b.result == Result::ongoing && b.choice.kind == Prompt::none) finish(actor,primary,phase,promoted);
    }
};

Step settle(const Board &parent, const Command &cmd, const IdSupply &supply, Events *events) {
    Step out{parent};
    try {
        Resolver{out.state, supply, events}.apply(cmd);
        out.status = out.state.choice.kind == Prompt::none ? Status::completed : Status::pending;
    } catch (const Unsupported &) {
        if (events) events->clear();
        out = {parent, Status::unsupported};
    }
    return out;
}
} // namespace

Step resolve(const Board &parent, const Command &cmd, const IdSupply &supply, Events *events) {
    if (events) events->clear();
    if (!valid(parent,cmd)) return Step{parent};
    return settle(parent,cmd,supply,events);
}

Step detail::resolve_generated(const Board &parent, Action route, const IdSupply &supply) {
#if defined(DUPRE_CHECK_GENERATED)
    if (!legal(parent,route)) throw std::logic_error("Ungenerated search action");
#endif
    return settle(parent,Command{route},supply,nullptr);
}
#if defined(DUPRE_CHECK_GENERATED)
// Debug-only differential check. Compare every active field. Inactive slots
// are deliberately different. Padding has no semantics.
static void check_generated_step(const Step &full, const Step &fast) {
    auto equal = [](bool same) {
        if (!same) throw std::logic_error("generated step mismatch");
    };
    equal(full.status == fast.status);
    if (fast.status == Status::unsupported) return;
    const Board &a = full.state, &b = fast.state;
    equal(a.cells == b.cells && a.count == b.count && a.actor == b.actor &&
          a.result == b.result && a.defeated == b.defeated && a.defeats == b.defeats &&
          a.passes == b.passes && a.cooldowns_disabled == b.cooldowns_disabled &&
          a.turn == b.turn && a.next_id == b.next_id && a.sequence == b.sequence &&
          memo::strict(a.last,b.last) && a.streams == b.streams);
    for (int i=0; i<a.count; ++i) equal(memo::same(a.pieces[i],b.pieces[i]));
    for (int i=0; i<2; ++i) {
        equal(a.stored[i].turns == b.stored[i].turns);
        equal(memo::same(a.stored[i].piece,b.stored[i].piece));
    }
    equal(a.mortar_count == b.mortar_count && a.queued == b.queued);
    for (int i=0; i<a.mortar_count; ++i) {
        const auto &x = a.mortars[i], &y = b.mortars[i];
        equal(x.id == y.id && x.owner == y.owner && x.landing == y.landing && x.anchor == y.anchor);
    }
    const auto &p = a.pursuit, &q = b.pursuit;
    equal(p.sources == q.sources && p.count == q.count && p.marks == q.marks && p.black_marks == q.black_marks);
    for (int i=0; i<p.count; ++i) {
        const auto &x = p.shots[i], &y = q.shots[i];
        equal(x.id == y.id && x.owner == y.owner && x.target == y.target &&
              x.due == y.due && x.at == y.at && x.mortars_before == y.mortars_before);
    }
    for (int i=0; i<a.queued; ++i) {
        const auto &x = a.queue[i], &y = b.queue[i];
        equal(x.sequence == y.sequence && x.caller == y.caller && x.event == y.event &&
              x.priority == y.priority);
    }
    const auto &x = a.choice, &y = b.choice;
    equal(x.kind == y.kind && x.caller == y.caller && x.primary == y.primary &&
          x.recipient == y.recipient && x.owner == y.owner && x.actor == y.actor &&
          x.sequence == y.sequence && x.phase == y.phase && x.promoted == y.promoted &&
          x.event == y.event && x.remaining == y.remaining && x.previous == y.previous &&
          x.released == y.released && x.targets == y.targets && x.count == y.count);
}
#endif

// Fresh generated primaries only. A descendant uses a different slot even
// when the same player keeps the turn. Prompts and public submissions take
// the original full copy path. The caller cannot use an unsupported result.
void detail::generated_into(Step &out, const Board &parent, Action route, const IdSupply &ids) {
    static_assert(std::is_standard_layout_v<Board> && std::is_trivially_copyable_v<Board>);
    static_assert(offsetof(Board,pieces) + 64*sizeof(Piece) == sizeof(Board));
    if (parent.count > parent.pieces.size() || &out.state == &parent)
        throw std::logic_error("invalid search scratch");
#if defined(DUPRE_CHECK_GENERATED)
    if (!legal(parent,route)) throw std::logic_error("Ungenerated search action");
    unsigned char before[sizeof(Board)];
    std::memcpy(before,&parent,sizeof(Board));
    for (auto &p : out.state.pieces) {
        p = {};
        p.id = 1;
        p.moved = p.stunned = p.reset_pending = p.initial_pending = true;
        p.hp = p.stun_timer = 255;
    }
#endif
    // Pieces must be last. All other state (including queue, cargo, marks
    // and rights) survives. add() and release() overwrite the whole slot.
    std::memcpy(&out.state,&parent,offsetof(Board,pieces) + parent.count*sizeof(Piece));
    try {
        Resolver{out.state,ids,nullptr}.apply(Command{route});
        out.status = out.state.choice.kind == Prompt::none ? Status::completed : Status::pending;
    } catch (const Unsupported &) {
        out.status = Status::unsupported;
    }
#if defined(DUPRE_CHECK_GENERATED)
    if (std::memcmp(before,&parent,sizeof(Board)))
        throw std::logic_error("modified search parent");
    const Step full = resolve(parent,Command{route},ids);
    check_generated_step(full,out);
#endif
}

} // namespace dupre
