#include "resolve.hpp"
#include <algorithm>
#include <cstdlib>
#include <stdexcept>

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
    if (ch.kind == Prompt::promotion)
        return std::find(promotions.begin(), promotions.end(), cmd.promotion) != promotions.end();
    return std::find(ch.targets.begin(), ch.targets.begin() + ch.count, cmd.target) != ch.targets.begin() + ch.count;
}

struct Resolver {
    Board &b;
    const IdSupply &ids;
    Events *events;
    Choice reaction{};

    Id allocate(bool entity = false) {
        const auto offset = b.next_id - ids.first;
        if (offset >= ids.pairs || b.next_id >= 0x7fffffff) throw Unsupported{};
        ++b.next_id;
        return static_cast<Id>(ids.base + 2 * offset + entity);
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

    void queue_raise(const Piece &victim) {
        if (b.defeats || (victim.type != Type::knight && victim.type != Type::bishop &&
                          victim.type != Type::rook && victim.type != Type::queen)) return;
        for (int i = 0; i < b.count; ++i) {
            const auto &p = b.pieces[i];
            if (p.type != Type::necromancer || !p.hp) continue;
            if (b.sequence >= 0x7fffffff) throw Unsupported{};
            ++b.sequence;
            if (reaction.kind == Prompt::none) {
                reaction.kind = Prompt::raise_dead;
                reaction.owner = p.side;
                reaction.caller = p.id;
                reaction.sequence = b.sequence;
                reaction.event = victim.at;
            } else {
                if (reaction.event != victim.at || reaction.waiting || reaction.owner == p.side)
                    throw Unsupported{};
                // Queue events follow piece order, selection priority does not.
                // The opponent of the acting side always answers first.
                reaction.waiting = p.id;
                reaction.waiting_sequence = b.sequence;
                if (p.side != b.actor) {
                    std::swap(reaction.caller, reaction.waiting);
                    std::swap(reaction.sequence, reaction.waiting_sequence);
                    reaction.owner = p.side;
                }
            }
            if (events) event("reaction_queued", {{"piece_id", Name{p.id}}, {"victim_id", Name{victim.id}},
                {"action_type", "raise_dead"}, {"event_coordinate", Point{victim.at}}, {"sequence", b.sequence}});
        }
    }

    void destroy(Square sq, bool announce = true) {
        const Piece victim = piece(sq);
        if (king(victim.type)) {
            if (b.defeats == 2) throw Unsupported{};
            b.defeated[b.defeats++] = victim.side;
        }
        queue_raise(victim);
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
        else victim.hp = static_cast<Byte>(remaining);
    }

    void landed(Id id, Square from, Square to) {
        if (events) event("piece_landed", {{"piece_id", Name{id}}, {"from", Point{from}}, {"to", Point{to}}});
    }

    void movement(Action a) {
        const Piece mover = piece(a.from);
        const Piece *target = b.at(a.to);
        const bool passant = mover.type == Type::pawn && !target && col(a.from) != col(a.to);
        if (king(mover.type) && std::abs(col(a.from) - col(a.to)) == 2) {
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
        } else if (passant || (target && target->hp <= mover.power)) {
            const Square captured = passant ? square(row(a.from), col(a.to)) : a.to;
            const Id victim = piece(captured).id;
            destroy(captured, false);
            move(a.from, a.to);
            if (events) {
                event("piece_captured", {{"attacker_id", Name{a.id}}, {"defender_id", Name{victim}},
                    {"from", Point{a.from}}, {"to", Point{a.to}}, {"captured_at", Point{captured}}});
                event("piece_destroyed", {{"piece_id", Name{victim}}, {"coordinate", Point{captured}}});
            }
            landed(a.id, a.from, a.to);
        } else if (target) {
            damage(a.to, mover.power);
        } else {
            move(a.from, a.to);
            if (events) event("piece_moved", {{"piece_id", Name{a.id}}, {"from", Point{a.from}}, {"to", Point{a.to}}});
            landed(a.id, a.from, a.to);
        }
        // The recorded target can be different from the final square.
        b.last = {a.id, mover.type, a.side, a.from, a.to};
        if (mover.type != Type::pawn && mover.type != Type::bone) return;
        const Piece *pawn = b.find(a.id);
        if (!pawn || !last_rank(*pawn)) return;
        if (mover.type == Type::bone) {
            destroy(pawn->at);
        } else if (!b.defeats) {
            if (reaction.kind != Prompt::none) throw Unsupported{};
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
        if (events) event("piece_promoted", {{"old_piece_id", Name{ch.caller}},
            {"new_piece_id", Name{replacement.id}}, {"piece_type", type}, {"coordinate", Point{at}}});
    }

    bool battle() {
        if (!b.defeats) return false;
        b.choice = {};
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
                         (p.type == Type::necromancer ? 2 : 0);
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
            if (p.type == Type::cannon || p.type == Type::necromancer || (king(p.type) && p.initial_pending))
                advance_cooldown(p);
        }
    }

    void finish(Side actor) {
        for (;;) {
            switch_turn();
            impact();
            if (battle()) return;
            // A delayed kill that opens another selection needs suspended
            // turn-entry context, outside the v1 wire format.
            if (reaction.kind != Prompt::none) throw Unsupported{};
            if (has_action(b)) break;
            ++b.passes;
            if (events) event("turn_passed", {{"color", b.actor}, {"count", int(b.passes)}});
            if (b.passes >= 6) {
                b.result = Result::draw;
                if (events) event("battle_finished", {{"result", "draw"}});
                return;
            }
        }
        b.passes = 0;
        if (events) event("action_finished", {{"color", actor}});
    }

    void summon(Side side, Square target, Byte sickness) {
        auto &pawn = add(Type::bone, side, target);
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
        if (events) event("reaction_finished", {{"piece_id", Name{ch.caller}}, {"action_type", "raise_dead"},
            {"event_coordinate", Point{ch.event}}, {"sequence", ch.sequence}, {"resolved", resolved}});
    }

    void prepare_raise(Id primary, Side actor) {
        auto &ch = reaction;
        ch.count = raise_targets(b, ch.event, ch.targets);
        if (!ch.count) {
            reaction_finished(ch, false);
            if (ch.waiting) {
                ch.caller = ch.waiting;
                ch.sequence = ch.waiting_sequence;
                reaction_finished(ch, false);
            }
            reaction = {};
            return;
        }
        ch.primary = primary;
        ch.actor = actor;
        b.choice = ch;
        if (events) {
            const Targets options{ch.targets, ch.count};
            event("reaction_selection_preparing", {{"piece_id", Name{ch.caller}}, {"action_type", "raise_dead"},
                {"event_coordinate", Point{ch.event}}, {"targets", options}, {"sequence", ch.sequence}});
            event("reaction_selection_requested", {{"piece_id", Name{ch.caller}}, {"action_type", "raise_dead"},
                {"targets", options}, {"sequence", ch.sequence}});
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
        if (ch.waiting) {
            reaction.kind = Prompt::raise_dead;
            reaction.event = ch.event;
            reaction.owner = ch.actor;
            reaction.caller = ch.waiting;
            reaction.sequence = ch.waiting_sequence;
        }
    }

    void launch(Piece &p, Square anchor) {
        if (b.mortar_count == b.mortars.size() || b.turn > 0x7ffffffc) throw Unsupported{};
        const auto blast = area(anchor);
        p.scheduled = 3;
        for (int i = 0; i < blast.count; ++i)
            if (const Piece *hit = b.at(blast.data[i]); hit && hit->side != p.side) p.scheduled = 4;
        Mortar &m = b.mortars[b.mortar_count++];
        m = {b.turn + 3, allocate(true), anchor, p.side};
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
            const auto blast = area(m.anchor);
            if (events) event("arc_mortar_impact", {{"entity_id", Name{m.id}}, {"affected_coordinates", blast}});
            for (int j = 0; j < blast.count; ++j)
                if (b.at(blast.data[j])) damage(blast.data[j], 1);
            if (events) event("autonomous_entity_removed", {{"entity_id", Name{m.id}}, {"reason", "impact"}});
        }
        while (b.mortar_count > retained) b.mortars[--b.mortar_count] = {};
    }

    void ability(Action a) {
        auto &p = piece(a.from);
        const bool cannon = p.type == Type::cannon;
        if (events) {
            const Piece *victim = b.at(a.to);
            event("ability_committed", {{"piece_id", Name{a.id}},
                {"ability_id", cannon ? "arc_mortar" : "summon_bone_pawn"},
                {"target", Point{a.to}}, {"target_piece_id", Name{victim ? victim->id : Id{}}}});
        }
        if (cannon) launch(p, a.to);
        else summon(a.side, a.to, 0);
        p.cooldown = 0;
        p.reset_pending = !b.cooldowns_disabled;
        if (events) event(p.reset_pending ? "cooldown_scheduled" : "cooldown_ready", {{"piece_id", Name{a.id}}});
    }

    void apply(const Command &cmd) {
        const Side actor = b.actor;
        const Id primary = cmd.answer == Prompt::none ? cmd.action.id : b.choice.primary;
        if (cmd.answer != Prompt::none) {
            const Choice ch = b.choice;
            b.choice = {};
            if (ch.kind == Prompt::promotion) promote(ch, cmd.promotion);
            else raise(ch, cmd.target);
        } else {
            if (events) event("action_started", {{"color", actor}});
            b.passes = 0;
            if (cmd.action.kind == Kind::move) movement(cmd.action);
            else ability(cmd.action);
        }
        if (battle() || b.choice.kind != Prompt::none) return;
        if (reaction.kind != Prompt::none) prepare_raise(primary, actor);
        if (b.choice.kind == Prompt::none) finish(actor);
    }
};
} // namespace

Step resolve(const Board &parent, const Command &cmd, const IdSupply &supply, Events *events) {
    if (events) events->clear();
    Step out{parent};
    if (!valid(parent, cmd)) return out;
    try {
        Resolver{out.state, supply, events}.apply(cmd);
        out.status = out.state.choice.kind == Prompt::none ? Status::completed : Status::pending;
    } catch (const Unsupported &) {
        if (events) events->clear();
        out = {parent, Status::unsupported};
    }
    return out;
}
} // namespace dupre
