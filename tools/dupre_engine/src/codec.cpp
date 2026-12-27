#include "codec.hpp"
#include <algorithm>
#include <charconv>
#include <cmath>
#include <limits>
#include <stdexcept>
#include <string_view>

namespace dupre::wire {
namespace {
constexpr const char *types[] = {"pawn", "bone_pawn", "knight", "bishop", "rook", "queen",
                                 "classic_king", "cannon_king", "necromancer_king", "arakne_king", "quarterly_initiative_king",
                                 "slime_king", "slime_pawn", "wraith_king", "minotaur_king"};
constexpr const char *streams[] = {"archer_volley", "lunacy", "wraith_curse_mark"};
constexpr const char *results[] = {"", "white", "black", "draw"};

void require(bool ok, const char *why) {
    if (!ok) throw std::invalid_argument(why);
}

// Versioned, closed schema. Each object checks its length and consumes
// every required key. Never silently default a rule-bearing field.
struct View {
    const cJSON *ptr;
    View operator[](const char *key) const {
        const cJSON *child = cJSON_GetObjectItemCaseSensitive(ptr, key);
        if (!child) throw std::invalid_argument(std::string("missing ") + key);
        return {child};
    }
    void fields(int count) const {
        require(cJSON_IsObject(ptr) && cJSON_GetArraySize(ptr) == count, "unsupported object fields");
    }
    int size() const {
        require(cJSON_IsArray(ptr), "expected array");
        return cJSON_GetArraySize(ptr);
    }
    View item(int i) const {
        const cJSON *child = cJSON_GetArrayItem(ptr, i);
        require(child, "missing array entry");
        return {child};
    }
    std::string text() const {
        require(cJSON_IsString(ptr), "expected string");
        return ptr->valuestring;
    }
    bool flag() const {
        require(cJSON_IsBool(ptr), "expected boolean");
        return cJSON_IsTrue(ptr);
    }
    int number(int low = 0, int high = std::numeric_limits<int>::max()) const {
        const double d = ptr->valuedouble;
        require(cJSON_IsNumber(ptr) && low <= d && d <= high && std::trunc(d) == d, "invalid integer");
        return static_cast<int>(d);
    }
    Square coordinate(bool optional = false) const {
        require(size() == 2, "invalid coordinate");
        const int r = item(0).number(-1, 7), c = item(1).number(-1, 7);
        if (optional && r == -1 && c == -1) return absent;
        require(inside(r, c), "off-board coordinate");
        return square(r, c);
    }
    Side side() const {
        const auto value = text();
        if (value == "white") return Side::white;
        require(value == "black", "invalid color");
        return Side::black;
    }
    Type type() const {
        const auto value = text();
        const auto found = std::find(std::begin(types), std::end(types), value);
        require(found != std::end(types), "unsupported piece");
        return static_cast<Type>(found - types);
    }
};

void zero_pair(View v) {
    v.fields(2);
    require(!v["white"].number() && !v["black"].number(), "unsupported Socratic turns");
}

Piece read_piece(Snapshot &s, View v) {
    v.fields(15);
    Piece p;
    p.id = s.intern(v["id"].text());
    p.at = v["coordinate"].coordinate();
    p.side = v["color"].side();
    p.type = v["type"].type();
    p.max_hp = v["max_hp"].number(1, 255);
    p.hp = v["current_hp"].number(0, p.max_hp);
    p.power = v["attack_power"].number(0, 255);
    p.moved = v["has_moved"].flag();
    p.stunned = v["stunned"].flag();
    p.stun_timer = v["stun_timer"].number(0, 255);
    p.cooldown = v["current_cooldown"].number(0, 255);
    p.reset_pending = v["cooldown_reset_pending"].flag();
    p.initial_pending = v["initial_cooldown_turn_pending"].flag();
    require(!(p.reset_pending && p.cooldown), "overlapping cooldowns");
    require(king(p.type) || !(p.cooldown || p.reset_pending || p.initial_pending), "non-king cooldown");
    const auto grants = v["granted_movement_types"];
    const int count = grants.size();
    require(!count || (!king(p.type) && count <= 4), "unsupported grant recipient");
    for (int i = 0; i < count; ++i) {
        const Type t = grants.item(i).type();
        require(!p.granted(t) && std::find(grant_options.begin(),grant_options.end(),t) != grant_options.end(),
                "invalid grant");
        p.grants[p.grant_count++] = t;
    }
    const auto custom = v["custom"];
    if (p.type == Type::slime) {
        custom.fields(2);
        s.board.cargo(p.side).turns = custom["engulf_turns_remaining"].number(0,2);
    } else if (p.type == Type::cannon && custom.ptr->child) {
        custom.fields(1);
        p.scheduled = custom["scheduled_arc_cooldown"].number(3, 4);
    } else {
        custom.fields(0);
    }
    return p;
}

void read_pieces(Snapshot &s, View units, const View *detail) {
    Board &b = s.board;
    const int count = units.size();
    require(count <= 64, "too many pieces");
    if (detail) require((*detail)["piece_order"].size() == count, "bad piece order size");
    std::array<Piece, 64> decoded{};
    int kings[2]{};
    for (int i = 0; i < count; ++i) {
        decoded[i] = read_piece(s, units.item(i));
        if (decoded[i].type == Type::wraith) {
            require(decoded[i].hp, "dead Wraith King");
            b.pursuit.sources[static_cast<int>(decoded[i].side)] = decoded[i].id;
        }
        if (king(decoded[i].type)) ++kings[static_cast<int>(decoded[i].side)];
        require(decoded[i].id == i + 1, "duplicate piece ID");
    }
    // Intern stored identities after every on-board ID, before reserving
    // IDs for future spawns. Reject nested kings before decoding the piece.
    for (int i = 0; i < count; ++i) if (decoded[i].type == Type::slime) {
        auto &cargo = b.cargo(decoded[i].side);
        auto snapshot = units.item(i)["custom"]["engulfed_piece"];
        if (!snapshot.ptr->child) {
            snapshot.fields(0);
            require(!cargo.turns, "timer without cargo");
            continue;
        }
        require(!king(snapshot["type"].type()) && !s.lookup(snapshot["id"].text()),
                "invalid cargo type or duplicate identity");
        cargo.piece = read_piece(s,snapshot);
        require(cargo.piece.hp, "dead cargo");
    }
    require(kings[0] <= 1 && kings[1] <= 1 &&
            (b.result != Result::ongoing || (kings[0] && kings[1])), "invalid king roster");
    for (int i = 0; i < count; ++i) {
        const Id id = detail ? s.lookup((*detail)["piece_order"].item(i).text()) : decoded[i].id;
        require(id && id <= count, "unknown order ID");
        const Piece &p = decoded[id - 1];
        require(!b.at(p.at), "overlap or repeated order ID");
        b.pieces[b.count++] = p;
        b.cells[p.at] = b.count;
    }
}

Id unique_id(Snapshot &s, View item) {
    const auto name = item["id"].text();
    require(!s.lookup(name), "duplicate effect or entity ID");
    return s.intern(name);
}

void check_source(const Snapshot &s, View item, Side owner) {
    const Id source = s.board.pursuit.source(owner);
    require(source && s.lookup(item["source_piece_id"].text()) == source, "invalid Wraith source");
}

void read_marks(Snapshot &s, View marks) {
    auto &p = s.board.pursuit;
    const int count = marks.size();
    require(count <= 64, "too many marks");
    for (int i = 0; i < count; ++i) {
        const auto m = marks.item(i);
        m.fields(6);
        require(m["type"].text() == "cursed_mark", "unsupported tile effect");
        m["custom"].fields(0);
        const Side owner = m["owner_color"].side();
        check_source(s,m,owner);
        const Square at = m["coordinate"].coordinate();
        require(!p.marks[at], "multiple marks on one square");
        p.marks[at] = unique_id(s,m);
        if (owner == Side::black) p.black_marks |= std::uint64_t{1} << at;
    }
}

void read_effects(Snapshot &s, View entities) {
    Board &b = s.board;
    auto &p = b.pursuit;
    const int count = entities.size();
    require(count <= static_cast<int>(b.mortars.size() + p.shots.size()), "too many entities");
    int owned[2]{};
    for (int i = 0; i < count; ++i) {
        const auto e = entities.item(i);
        e.fields(7);
        const Side owner = e["owner_color"].side();
        const Square at = e["coordinate"].coordinate();
        const Id id = unique_id(s,e);
        e["custom"].fields(1);
        if (e["type"].text() == "wraith") {
            check_source(s,e,owner);
            require(++owned[static_cast<int>(owner)] <= 2, "too many pursuits");
            const Id target = s.lookup(e["target_piece_id"].text());
            const Piece *unit = b.find(target);
            if (!unit && target) for (const auto &cargo : b.stored)
                if (cargo.piece.id == target) unit = &cargo.piece;
            require(unit && unit->hp && unit->side != owner, "invalid Wraith target");
            for (int k = 0; k < p.count; ++k)
                require(target != p.shots[k].target, "duplicate Wraith target");
            auto &shot = p.shots[p.count++];
            shot.id = id;
            shot.owner = owner;
            shot.at = at;
            shot.target = target;
            shot.due = e["custom"]["next_move_turn"].number(1);
            shot.mortars_before = b.mortar_count;
            continue;
        }
        require(e["type"].text() == "arc_mortar" && e["source_piece_id"].text().empty() &&
                e["target_piece_id"].text().empty(), "unsupported entity");
        require(b.mortar_count < b.mortars.size(), "too many mortars");
        Mortar &m = b.mortars[b.mortar_count++];
        m.id = id;
        m.owner = owner;
        m.anchor = at;
        require(row(m.anchor) < 7 && col(m.anchor) < 7, "invalid mortar anchor");
        m.landing = e["custom"]["landing_turn"].number(1);
    }
}

void read_history(Snapshot &s, View v, const View *detail) {
    if (cJSON_IsNull(v.ptr)) {
        if (detail) (*detail)["last_move"].fields(0);
        return;
    }
    v.fields(4);
    History &h = s.board.last;
    h.from = v["from"].coordinate();
    h.to = v["to"].coordinate();
    h.side = v["piece_color"].side();
    h.type = v["piece_type"].type();
    if (detail) {
        const auto exact = (*detail)["last_move"];
        exact.fields(5);
        require(h.from == exact["from"].coordinate() && h.to == exact["to"].coordinate() &&
                h.side == exact["piece_color"].side() && h.type == exact["piece_type"].type(),
                "inconsistent history");
        const auto id = exact["piece_id"].text();
        if (!id.empty()) h.id = s.intern(id); // may be absent from the live army
    } else {
        // ChessPositionCodec omits the ID. Match ClassicChessCore.import_position.
        const Piece *p = s.board.at(h.to);
        if (p && p->side == h.side && p->type == h.type) h.id = p->id;
    }
}

void read_choice(Snapshot &s, View v, View context) {
    Board &b = s.board;
    if (cJSON_IsNull(v.ptr)) {
        context.fields(0);
        return;
    }
    v.fields(10);
    const auto kind = v["kind"].text();
    const bool split = kind == "split";
    auto &choice = b.choice;
    choice.remaining = v["remaining"].number(1, split ? 2 : 1);
    choice.previous = v["previous_split_square"].coordinate(true);
    require(b.result == Result::ongoing && (split || choice.previous == absent) &&
            (v["kind"].text() == "movement_type_grant" || v["target_piece_id"].text().empty()),
            "unsupported prompt");
    Choice &ch = b.choice;
    ch.caller = s.lookup(v["piece_id"].text());
    ch.owner = v["owner"].side();
    ch.actor = context["action_owner"].side();
    ch.event = v["event_coordinate"].coordinate(true);
    ch.sequence = v["sequence"].number();
    const Piece *p = b.find(ch.caller);
    require(p && p->side == ch.owner, "wrong prompt owner");
    // Only the detailed replay driver imports interrupted states. Require a
    // completed move with a surviving primary and the full turn-entry context.
    if (ch.actor != b.actor) ch.phase = Phase::entry;
    if (ch.switched()) {
        context.fields(6);
        ch.primary = s.lookup(context["primary_piece_id"].text());
        const auto *source = b.find(ch.primary);
        require((split || kind == "raise_dead") && source && source->side == ch.actor && source->hp &&
                b.last.id == ch.primary && b.last.side == ch.actor && !b.passes && !b.defeats &&
                context["turn_switched"].flag() && context["completion_interrupted"].flag() &&
                context["wraith_phase_resolved"].flag() && !context["wraith_bonus_used"].flag() &&
                p->hp && ch.sequence && ch.sequence <= b.sequence, "invalid interrupted move");
    }
    const auto options = v["options"];
    if (split || kind == "engulf_release") {
        require(p->type == Type::slime && p->at == ch.event && p->hp && ch.sequence &&
                (ch.switched() || ch.sequence == b.sequence) && v["action_type"].text() == kind &&
                !context["wraith_bonus_used"].flag(), "invalid Slime prompt");
        if (cJSON_GetObjectItemCaseSensitive(context.ptr, "primary_piece_id")) {
            ch.primary = s.lookup(context["primary_piece_id"].text());
            const auto *source = b.find(ch.primary);
            require(source && source->side == ch.actor, "invalid Slime primary");
        }
        if (!ch.switched()) context.fields(ch.primary ? 3 : 2);
        ch.kind = split ? Prompt::split : Prompt::release;
        ch.count = vacancies(b,p->at,ch.targets);
        require(ch.count && options.size() == ch.count, "invalid Slime option count");
        for (int i = 0; i < ch.count; ++i)
            require(options.item(i).coordinate() == ch.targets[i], "invalid Slime target");
        if (!split) {
            const Cargo &stored = b.cargo(p->side);
            require(ch.primary == p->id && stored.piece.id && !stored.turns, "invalid forced release");
        } else if (ch.previous == absent) {
            require(ch.remaining == std::min(2,int(ch.count)), "invalid Split count");
        } else {
            const auto *spawn = b.at(ch.previous);
            const bool terminal = row(ch.previous) == (ch.owner == Side::white ? 0 : 7);
            require(ch.remaining == 1 && std::max(std::abs(row(ch.previous)-row(ch.event)),
                    std::abs(col(ch.previous)-col(ch.event))) == 1 &&
                    (terminal ? !spawn : spawn && spawn->type == Type::slime_pawn && spawn->side == ch.owner),
                    "invalid first Split square");
        }
    } else if (kind == "movement_type_grant") {
        context.fields(2);
        ch.recipient = s.lookup(v["target_piece_id"].text());
        const Piece *ally = b.find(ch.recipient);
        require(p->type == Type::quarterly && p->hp && !p->stunned && ch.owner == b.actor &&
                (b.cooldowns_disabled || (!p->cooldown && !p->reset_pending)) &&
                ally && ally != p && ally->side == b.actor && ch.event == absent && !ch.sequence &&
                v["action_type"].text().empty() && !context["wraith_bonus_used"].flag() &&
                options.size() == 4, "invalid grant prompt");
        ch.kind = Prompt::grant;
        for (int i = 0; i < 4; ++i)
            require(options.item(i).type() == grant_options[i], "unexpected grant order");
    } else if (v["kind"].text() == "promotion") {
        if (cJSON_GetObjectItemCaseSensitive(context.ptr, "wraith_bonus_used")) {
            ch.released = true;
            if (cJSON_GetObjectItemCaseSensitive(context.ptr, "primary_piece_id"))
                ch.primary = s.lookup(context["primary_piece_id"].text());
            context.fields(ch.primary ? 3 : 2);
            const Piece *slime = nullptr;
            for (int i = 0; i < b.count; ++i)
                if (b.pieces[i].type == Type::slime && b.pieces[i].side == b.actor) slime = &b.pieces[i];
            require(slime && (!ch.primary || ch.primary == slime->id) && !b.cargo(b.actor).piece.id &&
                    !context["wraith_bonus_used"].flag() && std::max(std::abs(row(slime->at)-row(p->at)),
                    std::abs(col(slime->at)-col(p->at))) == 1, "invalid release promotion");
        } else {
            context.fields(1);
            require(ch.actor == ch.owner, "wrong pawn owner");
        }
        require(p->type == Type::pawn && row(p->at) == (p->side == Side::white ? 0 : 7) &&
                ch.event == absent && !ch.sequence && v["action_type"].text().empty() &&
                options.size() == 4, "invalid promotion");
        ch.kind = Prompt::promotion;
        for (int i = 0; i < 4; ++i)
            require(options.item(i).type() == promotions[i], "unexpected promotion order");
    } else {
        // Spike Burst has an action owner but no primary move in the core context.
        const bool spike = !cJSON_GetObjectItemCaseSensitive(context.ptr, "primary_piece_id");
        if (!ch.switched()) context.fields(spike ? 2 : 3);
        const Piece *actor = nullptr;
        if (spike) {
            for (int i = 0; i < b.count; ++i) {
                const auto &q = b.pieces[i];
                if (q.type == Type::arakne && q.side == ch.actor && ch.event != absent &&
                    std::max(std::abs(row(q.at)-row(ch.event)),std::abs(col(q.at)-col(ch.event))) == 1 &&
                    !b.at(ch.event) && (q.reset_pending || b.cooldowns_disabled)) actor = &q;
            }
        } else {
            ch.primary = s.lookup(context["primary_piece_id"].text());
            actor = b.find(ch.primary);
        }
        require(v["kind"].text() == "raise_dead" && v["action_type"].text() == "raise_dead" &&
                p->type == Type::necromancer && ch.event != absent && actor && actor->side == ch.actor &&
                !context["wraith_bonus_used"].flag() && ch.sequence && ch.sequence <= b.sequence,
                "unsupported reaction");
        ch.kind = Prompt::raise_dead;
        ch.count = raise_targets(b, ch.event, ch.targets);
        require(ch.count && options.size() == ch.count, "invalid option count");
        for (int i = 0; i < ch.count; ++i)
            require(options.item(i).coordinate() == ch.targets[i], "invalid Raise Dead target");
    }
}

void read_interrupted_queue(Snapshot &s, View pending) {
    auto &b = s.board;
    const auto &ch = b.choice;
    const auto priority = [&](Prompt kind, Side side) {
        if (kind == Prompt::split) return Priority::split;
        return side == ch.actor ? Priority::own_raise : Priority::opposing_raise;
    };
    Reaction previous{ch.sequence, ch.caller, ch.event, priority(ch.kind, ch.owner)};
    require(pending.size() < static_cast<int>(b.queue.size()), "too many pending reactions");
    for (int i = 0; i < pending.size(); ++i) {
        const auto q = pending.item(i);
        require(q.size() == 5, "invalid reaction row");
        const Id id = s.lookup(q.item(0).text());
        const Piece *p = b.find(id);
        const auto at = q.item(4).coordinate();
        const auto kind = q.item(1).text();
        const bool split = kind == "split";
        require(p && p->hp && (split ? p->type == Type::slime && p->at == at :
                kind == "raise_dead" && p->type == Type::necromancer), "invalid interrupted caller");
        const auto seq = static_cast<std::uint32_t>(q.item(3).number(1));
        const auto rank = priority(split ? Prompt::split : Prompt::raise_dead, p->side);
        Reaction next{seq, id, at, rank};
        require(q.item(2).number() == static_cast<int>(rank) && seq <= b.sequence &&
                seq != ch.sequence && previous.precedes(next), "invalid interrupted order");
        for (int j = 0; j < b.queued; ++j)
            require(b.queue[j].sequence != seq, "duplicate reaction sequence");
        b.queue[b.queued++] = next;
        previous = next;
    }
}

void read_detail(Snapshot &s, View d) {
    Board &b = s.board;
    s.include_order = cJSON_GetObjectItemCaseSensitive(d.ptr, "entity_order") != nullptr;
    d.fields(s.include_order ? 13 : 12);
    if (s.include_order) {
        const auto order = d["entity_order"], entities = d["position"]["autonomous_entities"];
        require(order.size() == entities.size(), "invalid entity order size");
        for (int i = 0; i < order.size(); ++i)
            require(order.item(i).text() == entities.item(i)["id"].text(), "inconsistent entity order");
    }
    require(!b.pursuit.present() || cJSON_IsNull(d["choice"].ptr), "unsupported Wraith prompt");
    d["fool"].fields(0);
    zero_pair(d["socratic_turns"]);
    require(d["socratic"].text().empty() && d["victory"].text().empty(),
            "unsupported transient state");
    b.passes = d["passes"].number(0, 6);
    b.sequence = d["sequence"].number();
    read_choice(s, d["choice"], d["context"]);
    if (b.choice.switched()) return read_interrupted_queue(s, d["queue"]);
    require(d["queue"].size() <= 1, "unsupported queue");
    if (d["queue"].size()) {
        auto &ch = b.choice;
        const auto q = d["queue"].item(0);
        require(ch.kind == Prompt::raise_dead && ch.actor != ch.owner && q.size() == 5 &&
                q.item(1).text() == "raise_dead" && !q.item(2).number() && q.item(4).coordinate() == ch.event,
                "unsupported queued reaction");
        const Id id = s.lookup(q.item(0).text());
        const auto seq = static_cast<std::uint32_t>(q.item(3).number(1));
        const Piece *p = b.find(id);
        require(p && p->type == Type::necromancer && p->side == ch.actor &&
                seq <= b.sequence && seq != ch.sequence, "invalid queued caller");
        b.queue[b.queued++] = {seq, id, ch.event, Priority::own_raise};
    }
}
} // namespace

Id Snapshot::lookup(const std::string &name) const {
    const auto it = std::find(names.begin(), names.end(), name);
    return it == names.end() ? 0 : static_cast<Id>(it - names.begin());
}

Id Snapshot::intern(const std::string &name) {
    require(!name.empty(), "empty ID");
    if (const Id id = lookup(name)) return id;
    require(names.size() <= std::numeric_limits<Id>::max(), "ID table full");
    names.push_back(name);
    return static_cast<Id>(names.size() - 1);
}

Snapshot decode(const cJSON *input, bool detailed) {
    Snapshot s;
    Board &b = s.board;
    const View root{input};
    const View v = detailed ? root["position"] : root;
    v.fields(14);
    require(v["schema"].text() == "crpg_chess_position" && v["version"].number() == 5, "unsupported version");
    const View board = v["board"];
    board.fields(3);
    require(board["rows"].number() == 8 && board["columns"].number() == 8 &&
            board["type"].text() == "default", "unsupported board");
    b.actor = v["current_turn"].side();
    b.turn = v["global_turn_number"].number(1);
    b.next_id = v["next_state_id"].number(1);
    v["rules"].fields(1);
    b.cooldowns_disabled = v["rules"]["active_ability_cooldowns_disabled"].flag();
    const View battle = v["battle"];
    battle.fields(3);
    const auto result = std::find(std::begin(results), std::end(results), battle["result"].text());
    require(result != std::end(results), "unsupported battle result");
    b.result = static_cast<Result>(result - results);
    require(battle["over"].flag() == (b.result != Result::ongoing), "inconsistent battle result");
    const auto lost = battle["defeated_king_colors"];
    const int losses = lost.size();
    require(losses <= 2, "invalid defeat list");
    for (int i = 0; i < losses; ++i) b.defeated[b.defeats++] = lost.item(i).side();
    const View lunacy = v["lunacy"];
    lunacy.fields(3);
    require(!lunacy["white"].number() && !lunacy["black"].number(), "unsupported lunacy");
    zero_pair(lunacy["socratic_turns"]);
    const View rng = v["random_states"];
    rng.fields(3);
    for (int i = 0; i < 3; ++i) {
        const auto text = rng[streams[i]].text();
        auto &value = b.streams[i];
        const auto end = text.data() + text.size();
        const auto parsed = std::from_chars(text.data(), end, value);
        require(parsed.ec == std::errc{} && parsed.ptr == end && std::to_string(value) == text, "invalid RNG");
    }
    read_pieces(s, v["pieces"], detailed ? &root : nullptr);
    read_marks(s, v["tile_effects"]);
    read_effects(s, v["autonomous_entities"]);
    // Canonical public positions have already reserved all live ID suffixes.
    // A stale counter could cause a collision after promotion or summoning.
    for (const auto &name : s.names) {
        if (name.empty()) continue;
        const auto start = name.find_last_of('_');
        const char *part = name.data() + (start == std::string::npos ? 0 : start + 1);
        const auto end = name.data() + name.size();
        std::uint32_t suffix = 0;
        const auto parsed = std::from_chars(part, end, suffix);
        if (parsed.ptr == end && parsed.ec != std::errc::invalid_argument)
            require(parsed.ec == std::errc{} && suffix < b.next_id, "stale next ID");
    }
    read_history(s, v["last_move"], detailed ? &root : nullptr);
    if (detailed) read_detail(s, root);
    return s;
}

static Action read_action(const Snapshot &s, View a) {
    a.fields(6);
    Action action{s.lookup(a["piece_id"].text()), a["from"].coordinate(), a["target"].coordinate(),
                  a["color"].side(), static_cast<Kind>(a["kind"].number(0, 1))};
    const auto path = a["path"];
    if (action.kind == Kind::ability) {
        require(path.size() == 0, "ability path");
    } else {
        const int count = path.size();
        require((count == 1 || count == 2) && path.item(count - 1).coordinate() == action.to, "move path");
        if (count == 2) action.via = path.item(0).coordinate();
    }
    return action;
}

bool accepts(const Snapshot &s, const cJSON *descriptor) {
    try {
        return legal(s.board, read_action(s, {descriptor}));
    } catch (const std::invalid_argument &) {
        return false;
    }
}

Command command(const Snapshot &s, const cJSON *record) {
    // Invalid input maps to the always-illegal zero-ID command.
    try {
        View v{record};
        v.fields(1);
        Command cmd;
        if (cJSON_GetObjectItemCaseSensitive(record, "action")) {
            cmd.action = read_action(s, v["action"]);
        } else if (cJSON_IsString(v["option"].ptr)) {
            cmd.answer = s.board.choice.kind == Prompt::grant ? Prompt::grant : Prompt::promotion;
            cmd.selection = v["option"].type();
        } else {
            const auto kind = s.board.choice.kind;
            if (kind != Prompt::raise_dead && kind != Prompt::split && kind != Prompt::release) return {};
            cmd.answer = kind;
            cmd.target = v["option"].coordinate();
        }
        return cmd;
    } catch (const std::invalid_argument &) {
        return {};
    }
}

IdSupply reserve_ids(Snapshot &s, Id pairs) {
    const bool effects = s.board.pursuit.present();
    require(s.names.size() + (effects ? 3 : 2) * pairs <= std::numeric_limits<Id>::max(), "ID range too large");
    const IdSupply ids{s.board.next_id, static_cast<Id>(s.names.size()), pairs,
                       static_cast<Id>(effects ? s.names.size() + 2*pairs : 0)};
    for (int i = 0; i < pairs; ++i) {
        const std::string suffix = std::to_string(ids.first + i);
        require(s.intern("piece_" + suffix) == ids.base + 2*i &&
                s.intern("entity_" + suffix) == ids.base + 2*i + 1, "generated ID collides");
    }
    if (effects) for (int i = 0; i < pairs; ++i)
        require(s.intern("effect_" + std::to_string(ids.first + i)) == ids.effects + i, "effect ID collides");
    return ids;
}

namespace {
// Rebuild the record exclusively from the compact state and its name table.
// cJSON owns all children once attached to the containing array or object.
using Node = cJSON *;
Node object(std::initializer_list<std::pair<const char *, Node>> fields = {}) {
    auto dst = cJSON_CreateObject();
    for (const auto &field : fields) cJSON_AddItemToObject(dst, field.first, field.second);
    return dst;
}
Node array() { return cJSON_CreateArray(); }
void append(Node dst, Node item) { cJSON_AddItemToArray(dst, item); }
Node num(int n) { return cJSON_CreateNumber(n); }
Node flag(bool b) { return cJSON_CreateBool(b); }
Node str(const std::string &s) { return cJSON_CreateString(s.c_str()); }
Node color(Side s) { return str(s == Side::white ? "white" : "black"); }
Node type(Type t) { return str(types[static_cast<int>(t)]); }
Node coordinate(Square sq) {
    auto a = array();
    append(a, num(sq == absent ? -1 : row(sq)));
    append(a, num(sq == absent ? -1 : col(sq)));
    return a;
}
Node zeroes() { return object({{"white", num(0)}, {"black", num(0)}}); }

Node piece(const Snapshot &s, const Piece &p) {
    auto grants = array();
    for (int i = 0; i < p.grant_count; ++i) append(grants, type(p.grants[i]));
    auto custom = object();
    if (p.type == Type::slime) {
        const Cargo &cargo = s.board.cargo(p.side);
        cJSON_AddItemToObject(custom, "engulfed_piece", cargo.piece.id ? piece(s,cargo.piece) : object());
        cJSON_AddNumberToObject(custom, "engulf_turns_remaining", cargo.turns);
    }
    if (p.scheduled) cJSON_AddNumberToObject(custom, "scheduled_arc_cooldown", p.scheduled);
    return object({{"id", str(s.names.at(p.id))}, {"type", type(p.type)}, {"color", color(p.side)},
        {"coordinate", coordinate(p.at)}, {"has_moved", flag(p.moved)}, {"max_hp", num(p.max_hp)},
        {"current_hp", num(p.hp)}, {"attack_power", num(p.power)}, {"stunned", flag(p.stunned)},
        {"stun_timer", num(p.stun_timer)}, {"current_cooldown", num(p.cooldown)},
        {"initial_cooldown_turn_pending", flag(p.initial_pending)}, {"cooldown_reset_pending", flag(p.reset_pending)},
        {"granted_movement_types", grants}, {"custom", custom}});
}

Node history(const Snapshot &s, bool detailed) {
    const auto &h = s.board.last;
    if (h.from == absent) return detailed ? object() : cJSON_CreateNull();
    auto v = object({{"piece_color", color(h.side)}, {"piece_type", type(h.type)},
                     {"from", coordinate(h.from)}, {"to", coordinate(h.to)}});
    if (detailed) cJSON_AddItemToObject(v, "piece_id", str(s.names.at(h.id)));
    return v;
}

Node prompt(const Snapshot &s, Node context) {
    const Choice &ch = s.board.choice;
    if (ch.kind == Prompt::none) return cJSON_CreateNull();
    auto options = array();
    cJSON_AddItemToObject(context, "action_owner", color(ch.actor));
    if (ch.kind == Prompt::promotion) {
        if (ch.released) {
            if (ch.primary) cJSON_AddItemToObject(context, "primary_piece_id", str(s.names.at(ch.primary)));
            cJSON_AddBoolToObject(context, "wraith_bonus_used", false);
        }
        for (auto t : promotions) append(options, type(t));
    } else if (ch.kind == Prompt::grant) {
        cJSON_AddBoolToObject(context, "wraith_bonus_used", false);
        for (auto t : grant_options) append(options, type(t));
    } else {
        if (ch.primary) cJSON_AddItemToObject(context, "primary_piece_id", str(s.names.at(ch.primary)));
        if (!ch.promoted) cJSON_AddBoolToObject(context, "wraith_bonus_used", false);
        if (ch.phase != Phase::primary) {
            if (interrupted_completion(ch.phase)) cJSON_AddBoolToObject(context, "completion_interrupted", true);
            if (ch.switched()) cJSON_AddBoolToObject(context, "turn_switched", true);
            cJSON_AddBoolToObject(context, "wraith_phase_resolved", true);
        }
        for (int i = 0; i < ch.count; ++i) append(options, coordinate(ch.targets[i]));
    }
    const char *reaction = ch.kind == Prompt::split ? "split" : ch.kind == Prompt::release ?
        "engulf_release" : ch.kind == Prompt::raise_dead ? "raise_dead" : "";
    return object({{"kind", str(ch.kind == Prompt::grant ? "movement_type_grant" :
                         ch.kind == Prompt::promotion ? "promotion" : reaction)},
        {"action_type", str(reaction)}, {"owner", color(ch.owner)},
        {"piece_id", str(s.names.at(ch.caller))}, {"options", options}, {"target_piece_id", str(s.names.at(ch.recipient))},
        {"remaining", num(ch.remaining)}, {"previous_split_square", coordinate(ch.previous)},
        {"event_coordinate", coordinate(ch.event)}, {"sequence", num(ch.sequence)}});
}

Node position(const Snapshot &s) {
    const Board &b = s.board;
    auto pieces = array();
    for (Square sq = 0; sq < 64; ++sq)
        if (const Piece *p = b.at(sq)) append(pieces, piece(s, *p));
    auto lost = array();
    for (int i = 0; i < b.defeats; ++i) append(lost, color(b.defeated[i]));
    auto entities = array();
    const auto &p = b.pursuit;
    // The public codec sorts only when there are no Wraith projectiles.
    // Preserve the private board order for simultaneous impacts.
    auto sorted = b.mortars;
    if (!p.count) std::sort(sorted.begin(), sorted.begin() + b.mortar_count,
        [&](const Mortar &a, const Mortar &b) { return s.names.at(a.id) < s.names.at(b.id); });
    int j = 0;
    for (int i = 0; i <= b.mortar_count; ++i) {
        while (j < p.count && p.shots[j].mortars_before == i) {
            const auto &w = p.shots[j++];
            append(entities, object({{"type", str("wraith")}, {"id", str(s.names.at(w.id))},
                {"coordinate", coordinate(w.at)}, {"owner_color", color(w.owner)},
                {"source_piece_id", str(s.names.at(p.source(w.owner)))},
                {"target_piece_id", str(s.names.at(w.target))},
                {"custom", object({{"next_move_turn", num(w.due)}})}}));
        }
        if (i == b.mortar_count) break;
        const Mortar &m = sorted[i];
        append(entities, object({{"type", str("arc_mortar")}, {"id", str(s.names.at(m.id))},
            {"coordinate", coordinate(m.anchor)}, {"owner_color", color(m.owner)},
            {"source_piece_id", str("")}, {"target_piece_id", str("")},
            {"custom", object({{"landing_turn", num(m.landing)}})}}));
    }
    auto marks = array();
    if (p.present()) {
        std::array<Square,64> squares{};
        int count = 0;
        for (Square sq = 0; sq < 64; ++sq) if (p.marks[sq]) squares[count++] = sq;
        std::sort(squares.begin(), squares.begin()+count,
            [&](Square a, Square b) { return s.names.at(p.marks[a]) < s.names.at(p.marks[b]); });
        for (int i = 0; i < count; ++i) {
            const auto at = squares[i];
            const Side owner = (p.black_marks >> at) & 1 ? Side::black : Side::white;
            append(marks, object({{"type", str("cursed_mark")}, {"id", str(s.names.at(p.marks[at]))},
                {"coordinate", coordinate(at)}, {"owner_color", color(owner)},
                {"source_piece_id", str(s.names.at(p.source(owner)))}, {"custom", object()}}));
        }
    }
    auto rng = object();
    for (int i = 0; i < 3; ++i) cJSON_AddItemToObject(rng, streams[i], str(std::to_string(b.streams[i])));
    return object({{"schema", str("crpg_chess_position")}, {"version", num(5)},
        {"board", object({{"rows", num(8)}, {"columns", num(8)}, {"type", str("default")}})},
        {"current_turn", color(b.actor)}, {"last_move", history(s, false)}, {"pieces", pieces},
        {"global_turn_number", num(b.turn)}, {"next_state_id", num(b.next_id)},
        {"battle", object({{"over", flag(b.result != Result::ongoing)}, {"defeated_king_colors", lost},
                           {"result", str(results[static_cast<int>(b.result)])}})},
        {"rules", object({{"active_ability_cooldowns_disabled", flag(b.cooldowns_disabled)}})},
        {"lunacy", object({{"white", num(0)}, {"black", num(0)}, {"socratic_turns", zeroes()}})},
        {"autonomous_entities", entities}, {"tile_effects", marks}, {"random_states", rng}});
}
} // namespace

Document encode(const Snapshot &s, bool detailed) {
    if (!detailed) return Document(position(s), cJSON_Delete);
    const Board &b = s.board;
    auto order = array();
    for (int i = 0; i < b.count; ++i) append(order, str(s.names.at(b.pieces[i].id)));
    auto context = object();
    auto queue = array();
    for (int i = 0; i < b.queued; ++i) {
        const auto &r = b.queue[i];
        auto q = array();
        append(q, str(s.names.at(r.caller)));
        append(q, str(r.name()));
        append(q, num(static_cast<int>(r.priority)));
        append(q, num(r.sequence));
        append(q, coordinate(r.event));
        append(queue, q);
    }
    Document result(object({{"position", position(s)}, {"piece_order", order}, {"last_move", history(s, true)},
        {"choice", prompt(s, context)}, {"context", context}, {"sequence", num(b.sequence)},
        {"queue", queue}, {"passes", num(b.passes)}, {"fool", object()}, {"socratic", str("")},
        {"socratic_turns", zeroes()}, {"victory", str("")}}), cJSON_Delete);
    if (s.include_order) {
        auto ids = array();
        int j = 0;
        for (int i = 0; i <= b.mortar_count; ++i) {
            while (j < b.pursuit.count && b.pursuit.shots[j].mortars_before == i)
                append(ids, str(s.names.at(b.pursuit.shots[j++].id)));
            if (i < b.mortar_count) append(ids, str(s.names.at(b.mortars[i].id)));
        }
        cJSON_AddItemToObject(result.get(), "entity_order", ids);
    }
    return result;
}

Document descriptors(const Snapshot &s, const Actions &actions) {
    Document list(array(), cJSON_Delete);
    for (Action a : actions) {
        auto path = array();
        if (a.via != absent) append(path, coordinate(a.via));
        if (a.kind == Kind::move) append(path, coordinate(a.to));
        append(list.get(), object({{"piece_id", str(s.names.at(a.id))}, {"color", color(a.side)},
            {"kind", num(static_cast<int>(a.kind))}, {"from", coordinate(a.from)},
            {"target", coordinate(a.to)}, {"path", path}}));
    }
    return list;
}
namespace {
struct FieldWriter {
    const Snapshot &s;
    Node operator()(std::nullptr_t) const { return cJSON_CreateNull(); }
    Node operator()(int v) const { return num(v); }
    Node operator()(std::uint32_t v) const { return cJSON_CreateNumber(v); }
    Node operator()(bool v) const { return flag(v); }
    Node operator()(const char *v) const { return str(v); }
    Node operator()(Side v) const { return color(v); }
    Node operator()(Type v) const { return type(v); }
    Node operator()(Name v) const { return str(s.names.at(v.id)); }
    Node operator()(const Piece &v) const { return piece(s,v); }
    Node operator()(Point v) const { return coordinate(v.sq); }
    Node operator()(const Targets &v) const {
        auto values = array();
        for (int i = 0; i < v.count; ++i) append(values, coordinate(v.data[i]));
        return values;
    }
    Node operator()(GrantOptions) const {
        auto values = array();
        for (auto t : grant_options) append(values, type(t));
        return values;
    }
    Node operator()(PromotionOptions) const {
        auto values = array();
        for (auto t : promotions) append(values, type(t));
        return values;
    }
};
} // namespace

Document trace(const Snapshot &s, const Events &events) {
    Document out(array(), cJSON_Delete);
    for (const auto &event : events) {
        auto fields = object();
        for (const auto &f : event.data)
            cJSON_AddItemToObject(fields, f.key, std::visit(FieldWriter{s}, f.value));
        append(out.get(), object({{"kind", str(event.kind)}, {"data", fields}}));
    }
    return out;
}
} // namespace dupre::wire
