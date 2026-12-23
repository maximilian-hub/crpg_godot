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
                                 "classic_king", "cannon_king", "necromancer_king"};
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
    require(v["granted_movement_types"].size() == 0, "unsupported grant");
    const auto custom = v["custom"];
    if (p.type == Type::cannon && custom.ptr->child) {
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
        if (king(decoded[i].type)) ++kings[static_cast<int>(decoded[i].side)];
        require(decoded[i].id == i + 1, "duplicate piece ID");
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

void read_effects(Snapshot &s, View entities) {
    Board &b = s.board;
    const int count = entities.size();
    require(count <= static_cast<int>(b.mortars.size()), "too many mortars");
    for (int i = 0; i < count; ++i) {
        const auto e = entities.item(i);
        e.fields(7);
        require(e["type"].text() == "arc_mortar" && e["source_piece_id"].text().empty() &&
                e["target_piece_id"].text().empty(), "unsupported entity");
        Mortar &m = b.mortars[b.mortar_count++];
        const auto name = e["id"].text();
        require(!s.lookup(name), "duplicate entity ID");
        m.id = s.intern(name);
        m.owner = e["owner_color"].side();
        m.anchor = e["coordinate"].coordinate();
        require(row(m.anchor) < 7 && col(m.anchor) < 7, "invalid mortar anchor");
        e["custom"].fields(1);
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
    require(b.result == Result::ongoing && v["remaining"].number() == 1 &&
            v["previous_split_square"].coordinate(true) == absent && v["target_piece_id"].text().empty(),
            "unsupported prompt");
    Choice &ch = b.choice;
    ch.caller = s.lookup(v["piece_id"].text());
    ch.owner = v["owner"].side();
    ch.actor = context["action_owner"].side();
    ch.event = v["event_coordinate"].coordinate(true);
    ch.sequence = v["sequence"].number();
    const Piece *p = b.find(ch.caller);
    require(p && p->side == ch.owner && ch.actor == b.actor, "wrong prompt owner");
    const auto options = v["options"];
    if (v["kind"].text() == "promotion") {
        context.fields(1);
        require(p->type == Type::pawn && row(p->at) == (p->side == Side::white ? 0 : 7) &&
                ch.event == absent && !ch.sequence && v["action_type"].text().empty() &&
                options.size() == 4, "invalid promotion");
        ch.kind = Prompt::promotion;
        for (int i = 0; i < 4; ++i)
            require(options.item(i).type() == promotions[i], "unexpected promotion order");
    } else {
        context.fields(3);
        ch.primary = s.lookup(context["primary_piece_id"].text());
        const Piece *actor = b.find(ch.primary);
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

void read_detail(Snapshot &s, View d) {
    Board &b = s.board;
    d.fields(12);
    d["fool"].fields(0);
    zero_pair(d["socratic_turns"]);
    require(d["queue"].size() <= 1 && d["socratic"].text().empty() && d["victory"].text().empty(),
            "unsupported transient state");
    b.passes = d["passes"].number(0, 6);
    b.sequence = d["sequence"].number();
    read_choice(s, d["choice"], d["context"]);
    if (d["queue"].size()) {
        auto &ch = b.choice;
        const auto q = d["queue"].item(0);
        require(ch.kind == Prompt::raise_dead && ch.actor != ch.owner && q.size() == 5 &&
                q.item(1).text() == "raise_dead" && !q.item(2).number() && q.item(4).coordinate() == ch.event,
                "unsupported queued reaction");
        ch.waiting = s.lookup(q.item(0).text());
        ch.waiting_sequence = q.item(3).number(1);
        const Piece *p = b.find(ch.waiting);
        require(p && p->type == Type::necromancer && p->side == ch.actor &&
                ch.waiting_sequence <= b.sequence && ch.waiting_sequence != ch.sequence,
                "invalid queued caller");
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
    require(v["tile_effects"].size() == 0, "unsupported tile effects");
    read_pieces(s, v["pieces"], detailed ? &root : nullptr);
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
        require(path.size() == 1 && path.item(0).coordinate() == action.to, "move path");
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
            cmd.answer = Prompt::promotion;
            cmd.promotion = v["option"].type();
        } else {
            cmd.answer = Prompt::raise_dead;
            cmd.target = v["option"].coordinate();
        }
        return cmd;
    } catch (const std::invalid_argument &) {
        return {};
    }
}

IdSupply reserve_ids(Snapshot &s, Id pairs) {
    require(s.names.size() + 2 * pairs <= std::numeric_limits<Id>::max(), "ID range too large");
    const IdSupply ids{s.board.next_id, static_cast<Id>(s.names.size()), pairs};
    for (int i = 0; i < pairs; ++i) {
        const std::string suffix = std::to_string(ids.first + i);
        require(s.intern("piece_" + suffix) == ids.base + 2*i &&
                s.intern("entity_" + suffix) == ids.base + 2*i + 1, "generated ID collides");
    }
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
    auto custom = object();
    if (p.scheduled) cJSON_AddNumberToObject(custom, "scheduled_arc_cooldown", p.scheduled);
    return object({{"id", str(s.names.at(p.id))}, {"type", type(p.type)}, {"color", color(p.side)},
        {"coordinate", coordinate(p.at)}, {"has_moved", flag(p.moved)}, {"max_hp", num(p.max_hp)},
        {"current_hp", num(p.hp)}, {"attack_power", num(p.power)}, {"stunned", flag(p.stunned)},
        {"stun_timer", num(p.stun_timer)}, {"current_cooldown", num(p.cooldown)},
        {"initial_cooldown_turn_pending", flag(p.initial_pending)}, {"cooldown_reset_pending", flag(p.reset_pending)},
        {"granted_movement_types", array()}, {"custom", custom}});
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
        for (auto t : promotions) append(options, type(t));
    } else {
        cJSON_AddItemToObject(context, "primary_piece_id", str(s.names.at(ch.primary)));
        cJSON_AddBoolToObject(context, "wraith_bonus_used", false);
        for (int i = 0; i < ch.count; ++i) append(options, coordinate(ch.targets[i]));
    }
    return object({{"kind", str(ch.kind == Prompt::promotion ? "promotion" : "raise_dead")},
        {"action_type", str(ch.kind == Prompt::promotion ? "" : "raise_dead")}, {"owner", color(ch.owner)},
        {"piece_id", str(s.names.at(ch.caller))}, {"options", options}, {"target_piece_id", str("")},
        {"remaining", num(1)}, {"previous_split_square", coordinate(absent)},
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
    // The position codec sorts IDs lexically (entity_1000 precedes entity_999).
    // Never sort the board itself, as impacts follow insertion order.
    auto sorted = b.mortars;
    std::sort(sorted.begin(), sorted.begin() + b.mortar_count,
              [&](const Mortar &a, const Mortar &b) { return s.names.at(a.id) < s.names.at(b.id); });
    for (int i = 0; i < b.mortar_count; ++i) {
        const Mortar &m = sorted[i];
        append(entities, object({{"type", str("arc_mortar")}, {"id", str(s.names.at(m.id))},
            {"coordinate", coordinate(m.anchor)}, {"owner_color", color(m.owner)},
            {"source_piece_id", str("")}, {"target_piece_id", str("")},
            {"custom", object({{"landing_turn", num(m.landing)}})}}));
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
        {"autonomous_entities", entities}, {"tile_effects", array()}, {"random_states", rng}});
}
} // namespace

Document encode(const Snapshot &s, bool detailed) {
    if (!detailed) return Document(position(s), cJSON_Delete);
    const Board &b = s.board;
    auto order = array();
    for (int i = 0; i < b.count; ++i) append(order, str(s.names.at(b.pieces[i].id)));
    auto context = object();
    auto queue = array();
    if (b.choice.waiting) {
        auto q = array();
        append(q, str(s.names.at(b.choice.waiting)));
        append(q, str("raise_dead"));
        append(q, num(0));
        append(q, num(b.choice.waiting_sequence));
        append(q, coordinate(b.choice.event));
        append(queue, q);
    }
    return Document(object({{"position", position(s)}, {"piece_order", order}, {"last_move", history(s, true)},
        {"choice", prompt(s, context)}, {"context", context}, {"sequence", num(b.sequence)},
        {"queue", queue}, {"passes", num(b.passes)}, {"fool", object()}, {"socratic", str("")},
        {"socratic_turns", zeroes()}, {"victory", str("")}}), cJSON_Delete);
}

Document descriptors(const Snapshot &s, const Actions &actions) {
    Document list(array(), cJSON_Delete);
    for (Action a : actions) {
        auto path = array();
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
    Node operator()(int v) const { return num(v); }
    Node operator()(std::uint32_t v) const { return cJSON_CreateNumber(v); }
    Node operator()(bool v) const { return flag(v); }
    Node operator()(const char *v) const { return str(v); }
    Node operator()(Side v) const { return color(v); }
    Node operator()(Type v) const { return type(v); }
    Node operator()(Name v) const { return str(s.names.at(v.id)); }
    Node operator()(Point v) const { return coordinate(v.sq); }
    Node operator()(const Targets &v) const {
        auto values = array();
        for (int i = 0; i < v.count; ++i) append(values, coordinate(v.data[i]));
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
