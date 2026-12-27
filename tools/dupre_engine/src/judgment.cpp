#include "judgment.hpp"
#include <algorithm>
#include <cmath>

namespace dupre {
namespace {
int pursuit_value(const Board &b, Side perspective);

int material(Type type) {
    switch (type) {
    case Type::rook: return 5;
    case Type::queen: return 9;
    case Type::knight:
    case Type::bishop: return 3;
    default: return 1;
    }
}

// Attack geometry includes defended squares. In a projection the old origin
// is empty, and a newly summoned pawn may interrupt a ray.
// Piece types allowed for a displacement on an empty board. Static
// geometry only. Obstacles, grant lists and effects stay on the board.
struct Ray {
    std::uint16_t allowed[2]{};
    std::int8_t step{};
};
static_assert(static_cast<unsigned>(Type::minotaur)==14);
constexpr auto rays=[] {
    std::array<Ray,225> result{};
    for (int r=-7;r<=7;++r) for (int c=-7;c<=7;++c) {
        if (!r && !c) continue;
        auto &v=result[(r+7)*15+(c+7)];
        const int x=r>0 ? r : -r, y=c>0 ? c : -c;
        const bool adjacent=x<=1 && y<=1;
        if (!adjacent && (x==y || !x || !y))
            v.step=8*((r>0)-(r<0))+(c>0)-(c<0);
        const auto bit=[](Type type) { return 1u<<static_cast<unsigned>(type); };
        const unsigned kings=((bit(Type::minotaur)<<1)-bit(Type::classic)) & ~bit(Type::slime_pawn);
        const unsigned pawn=bit(Type::pawn)|bit(Type::slime_pawn)|bit(Type::bone);
        unsigned all=adjacent ? kings : 0;
        if (x*y==2) all|=bit(Type::knight);
        if (x==y) all|=bit(Type::bishop)|bit(Type::queen);
        if (!x || !y) all|=bit(Type::rook)|bit(Type::queen);
        v.allowed[0]=all|((r==-1 && y==1) ? pawn : 0u);
        v.allowed[1]=all|((r==1 && y==1) ? pawn : 0u);
    }
    return result;
}();

bool reaches(const Board &b, const Piece &p, Type type, Square from, Square to, Square blocker) {
    if (from>=absent || to>=absent) return false;
    // Map differences to a 15 by 15 grid. No wrapping around the file.
    const auto &ray=rays[112 + int(to)-int(from) + 7*(row(to)-row(from))];
    if (!(ray.allowed[static_cast<unsigned>(p.side)] & (1u<<static_cast<unsigned>(type)))) return false;
    if (ray.step) {
        for (int i=from+ray.step;i!=to;i+=ray.step)
            if (i==blocker || (i!=p.at && b.at(i))) return false;
    }
    return true;
}

bool geometry(const Board &b, const Piece &p, Square from, Square to, Square blocker = absent) {
    if (p.stunned || !p.hp || (p.type == Type::slime && b.cargo(p.side).piece.id)) return false;
    if (reaches(b,p,p.type,from,to,blocker)) return true;
    for (int i = 0; i < p.grant_count; ++i)
        if (reaches(b,p,p.grants[i],from,to,blocker)) return true;
    return false;
}

bool attacked(const Board &b, const Piece &victim) {
    for (int i = 0; i < b.count; ++i) {
        const Piece &p = b.pieces[i];
        if (p.side != victim.side && attacks(b,p,victim.at)) return true;
    }
    return false;
}

int shields(const Board &b, const Piece &caller, Square to) {
    int prevented = 0;
    for (int i = 0; i < b.count; ++i) {
        const Piece &p = b.pieces[i];
        if (p.side != caller.side && attacks(b,p,caller.at) && !geometry(b,p,p.at,caller.at,to))
            ++prevented;
    }
    return prevented;
}

bool cannon_pressure(const Board &b, Action a) {
    double value = 0.2;
    for (int delta : {0,1,8,9}) {
        const Piece *p = b.at(a.to + delta);
        if (!p) continue;
        if (king(p->type) && p->side != a.side) return true;
        double v = king(p->type) ? 20 : material(p->type);
        if (p->hp <= 1) v *= 1.25;
        value += p->side != a.side ? v : -v * 1.5;
    }
    return value >= 8;
}

// Half-point units match the backend's protected-target discount. Evaluate
// a potential grant against the recipient's native destinations, including
// while the prompt prevents ordinary action generation.
int grant_score(const Board &b, const Piece &p, Type option) {
    if (p.granted(option) || p.type == option ||
        (p.type == Type::queen && (option == Type::rook || option == Type::bishop))) return -1;
    int score = 2;
    if (p.type == Type::pawn) score += 16;
    if ((p.type == Type::rook && option == Type::bishop) ||
        (p.type == Type::bishop && option == Type::rook)) score += 22;
    for (int i = 0; i < b.count; ++i) {
        const Piece &target = b.pieces[i];
        if (target.side == p.side || !reaches(b,p,option,p.at,target.at,absent) ||
            reaches(b,p,p.type,p.at,target.at,absent)) continue;
        if (king(target.type)) { score += 80; continue; }
        bool defended = false;
        for (int j = 0; j < b.count && !defended; ++j) {
            const Piece &q = b.pieces[j];
            defended = q.side == target.side && attacks(b,q,target.at);
        }
        score += defended ? material(target.type) : 24 + 2*material(target.type);
    }
    return score;
}

// Only rooks and queens affect quiet threats. A summoned bone
// pawn can also threaten a king. Build this list once per board.
struct TargetsToThreaten {
    std::array<const Piece *,64> list;
    int n = 0;
    explicit TargetsToThreaten(const Board &b) {
        for (int i = 0; i < b.count; ++i) {
            const Piece &p = b.pieces[i];
            if (p.side != b.actor && (material(p.type) >= 5 || king(p.type)))
                list[n++] = &p;
        }
    }
};

int category(const Board &b, Action a, const TargetsToThreaten &targets) {
    const Piece &p = *b.at(a.from);
    const Piece *target = b.at(a.to);
    // Summoning does not attack the target on this action.
    if (a.kind == Kind::ability && p.type == Type::wraith) return 0;
    if (a.kind == Kind::ability && p.type == Type::minotaur) {
        if (!target || target->side == p.side) return 0;
        if (!king(target->type)) return 2;
        return target->hp <= 2 ? 4 : 3;
    }
    const bool summon = a.kind == Kind::ability && p.type == Type::necromancer;
    if (a.kind == Kind::ability && p.type == Type::quarterly) {
        const int bonus = b.turn % 4 == 0 ? 48 : -24;
        for (Type option : grant_options) {
            const int score = grant_score(b,*target,option);
            if (score >= 0 && score + bonus >= 40) return 1;
        }
        return 0;
    }
    if (a.kind == Kind::ability && p.type == Type::cannon) return cannon_pressure(b,a);
    Piece projected = p;
    if (summon) {
        if (row(a.to) == (a.side == Side::white ? 0 : 7) || target) return 0;
        if (shields(b,p,a.to)) return 1;
        projected.type = Type::bone;
        projected.at = a.to;
    } else if (target && target->side != p.side) {
        if (!king(target->type)) return 2;
        return p.power >= target->hp ? 4 : 3;
    }
    for (int i = 0; i < targets.n; ++i) {
        const Piece *other = targets.list[i];
        if (other == target || (!summon && king(other->type))) continue;
        if (geometry(b,projected,a.to,other->at)) return 1;
    }
    return 0;
}
} // namespace

bool attacks(const Board &b, const Piece &p, Square target) {
    return geometry(b,p,p.at,target);
}

static int general_score(const Board &b, Side perspective, int ply) {
    if (b.result == Result::draw) return 0;
    if (b.result != Result::ongoing) return won(b.result,perspective) ? victory - ply : ply - victory;
    int total = b.pursuit.count ? pursuit_value(b,perspective) : 0;
    for (int i = 0; i < b.count; ++i) {
        const Piece &p = b.pieces[i];
        const int value = king(p.type) ? 50*p.hp - 10*attacked(b,p) : 10*material(p.type);
        total += p.side == perspective ? value : -value;
    }
    return total;
}

int evaluate(const Board &b, Side perspective, int ply) {
    if (b.result == Result::draw) return 0;
    if (b.result != Result::ongoing) return won(b.result,perspective) ? victory - ply : ply - victory;
    int total = b.pursuit.count ? pursuit_value(b,perspective) : 0;
    const Piece *enemy[2]{};
    int points[2]{};
    for (int i=0;i<b.count;++i) {
        const Piece &p=b.pieces[i];
        const int side=static_cast<int>(p.side);
        if (king(p.type)) {
            // Preserve the general scorer on authored positions with
            // multiple kings of one side.
            if (enemy[1-side]) return general_score(b,perspective,ply);
            enemy[1-side]=&p;
            points[side]+=5*p.hp;
        } else points[side]+=material(p.type);
    }
    if (!enemy[0] || !enemy[1]) return general_score(b,perspective,ply);
    bool hit[2]{};
    for (int i=0;i<b.count;++i) {
        const auto &p=b.pieces[i];
        const int side=static_cast<int>(p.side);
        if (!hit[side] && attacks(b,p,enemy[side]->at)) hit[side]=true;
    }
    const int value=10*(points[0]-points[1]+int(hit[0])-int(hit[1]));
    return total+(perspective==Side::white ? value : -value);
}

// Valid only at a static leaf with a direct handoff. No other effect
// can then depend on the grant. The grantor cannot improve the material
// or HP term, or own king safety. The only remaining term is whether
// the recipient attacks the other king. Revisit if evaluate changes.
bool grant_at_ceiling(const Board &prompt, const Board &after) {
    if (prompt.mortar_count || prompt.queued ||
            prompt.stored[0].piece.id || prompt.stored[1].piece.id ||
            after.actor == prompt.actor || after.result != Result::ongoing ||
            after.turn != prompt.turn + (prompt.actor == Side::black)) return false;
    // Pursuit advances only for the actor completing this primary.
    // An inactive shot changes neither the settled state nor the
    // estimated range of a king when a non-king receives a grant.
    for (int i = 0; i < prompt.pursuit.count; ++i) {
        const auto &shot = prompt.pursuit.shots[i];
        if (shot.owner == prompt.actor && shot.due <= prompt.turn) return false;
    }
    const auto *target = after.find(prompt.choice.recipient);
    if (!target || king(target->type) || target->side != prompt.actor) return false;
    for (int i = 0; i < after.count; ++i) {
        const auto &other = after.pieces[i];
        if (other.side != after.actor || !king(other.type)) continue;
        if (attacks(after,*target,other.at)) return true;
        Piece all = *target;
        all.grants = grant_options;
        all.grant_count = grant_options.size();
        return !attacks(after,all,other.at);
    }
    return false;
}

static int base_priority(const Board &b, Action a) {
    if (a.kind == Kind::ability && b.at(a.from)->type == Type::wraith) {
        // The zero-work fallback uses this same priority. Postpone
        // replacing a due shot at the king, even when re-targeting it.
        const auto *old = b.pursuit.replacement(a.side);
        if (old && old->due <= b.turn) {
            const auto *p = b.find(old->target);
            if (p && king(p->type)) return -1;
        }
        return 500;
    }
    const Piece *target = b.at(a.to);
    if (a.kind == Kind::ability && b.at(a.from)->type == Type::minotaur) {
        // Avoid self-stunning and friendly fire in a zero-work fallback.
        if (!target || target->side == a.side) return -1;
        if (king(target->type) && target->hp <= 2) return 10000;
    }
    if (target && target->side != a.side)
        return king(target->type) ? 10000 : 1000 + material(target->type);
    return a.kind == Kind::ability ? 500 : 0;
}

std::vector<Ranked> rank(const Board &b, const Actions &legal, const CutHistory *pattern) {
    std::vector<Ranked> result;
    rank_into(b,legal,pattern,result);
    return result;
}

void rank_into(const Board &b, const Actions &legal, const CutHistory *pattern,
               std::vector<Ranked> &result, bool first_only) {
    const auto hints = order_hints(b);
    result.clear();
    result.reserve(legal.size());
    const TargetsToThreaten targets(b);
    for (Action a : legal) {
        const int c = category(b,a,targets);
        result.push_back({a,static_cast<int>(result.size()),c,10000*c + priority(b,a,hints),pattern ? pattern->bias(a) : 0});
    }
    if (!first_only) std::sort(result.begin(),result.end(),earlier);
    else if (!result.empty()) {
        const auto it = std::min_element(result.begin(),result.end(),earlier);
        if (it != result.begin()) std::iter_swap(it,result.begin());
    }
}

namespace {
// With no prompt, an unstunned king can still move to or attack any
// neighboring square free of its allies. A Spit Out can fill such a square.
bool may_pass(const Board &b, const Piece &k) {
    if (k.stunned || b.cargo(k.side).piece.id || b.cargo(b.actor).piece.id) return true;
    for (int r = row(k.at)-1; r <= row(k.at)+1; ++r)
        for (int c = col(k.at)-1; c <= col(k.at)+1; ++c) if (inside(r,c)) {
            const Piece *p = b.at(square(r,c));
            if (!p || p->side != k.side) return false;
        }
    return true;
}

// A projectile can spend only adjacent marks in a single activation.
// Ignore the actual route and competing projectiles here. Connectivity
// is a necessary condition only when no new mark can appear.
std::uint64_t neighbors(std::uint64_t v) {
    const auto across = v | ((v & 0xfefefefefefefefeULL) >> 1) | ((v & 0x7f7f7f7f7f7f7f7fULL) << 1);
    return across | (across >> 8) | (across << 8);
}

// Estimate the cost of a lethal pursuit without making a terminal claim.
// Expand the king's possible destinations on an empty board. Blockers,
// stuns and contacts can only shrink this ordinary walking range.
int pursuit_value(const Board &b, Side perspective) {
    int value = 0;
    for (int i = 0; i < b.pursuit.count; ++i) {
        const auto &w = b.pursuit.shots[i];
        const auto *k = b.find(w.target);
        if (!k || k->hp != 1 || !king(k->type)) continue;
        const bool defending = b.actor == k->side;
        const auto next = b.turn + (defending && w.owner == Side::white);
        const auto turns = (w.due > next ? w.due - next : 0) + defending;
        // Skip routes whose range cannot be estimated with ordinary steps.
        if (turns > 3 || (turns && (k->type == Type::arakne || k->type == Type::minotaur || k->grant_count ||
            (!k->moved && k->at == square(k->side == Side::white ? 7 : 0,4))))) continue;
        auto possible = std::uint64_t{1} << k->at;
        for (unsigned j = 0; j < turns; ++j) possible = neighbors(possible);

        // One activation can cross the entire connected chain of marks.
        // A changed mark, a destroyed source or a replacement can still
        // prevent the hit. Use one HP of evaluation, never a mate score.
        auto danger = neighbors(std::uint64_t{1} << w.at);
        if (possible & ~danger) {
            std::uint64_t marks = 0;
            for (Square s = 0; s < 64; ++s)
                if (b.pursuit.marks[s]) marks |= std::uint64_t{1} << s;
            while (const auto step = danger & marks) {
                danger |= neighbors(step);
                marks &= ~step;
            }
        }
        if (!(possible & ~danger)) value += perspective == k->side ? -50 : 50;
    }
    return value;
}

bool connected(const Pursuit &p, Square at, Square target) {
    const auto goal = std::uint64_t{1} << target;
    auto reached = neighbors(std::uint64_t{1} << at);
    if (reached & goal) return true;
    std::uint64_t marks = 0;
    for (Square s = 0; s < 64; ++s) if (p.marks[s]) marks |= std::uint64_t{1} << s;
    while (const auto next = reached & marks) {
        reached = neighbors(next);
        if (reached & goal) return true;
        marks &= ~next;
    }
    return false;
}

WinScreen hazards(const Board &b, const Piece &k) {
    WinScreen test{&k};
    const auto &p = b.pursuit;
    bool earlier = false;
    for (int i = 0; i < p.count; ++i) {
        const auto &w = p.shots[i];
        if (w.owner != b.actor) continue;
        if (w.target == k.id) {
            // The second and fourth forced passes can activate a later
            // shot. No new summon can fire before the six-pass draw.
            if (w.due <= b.turn) {
                test.shot = &w;
                test.needs_mark = !earlier && !connected(p,w.at,k.at);
            } else if (w.due <= b.turn+2 && may_pass(b,k)) {
                // Passes can change the marks, but this shot can still
                // deal at most one damage before this command settles.
                test.shot = &w;
            }
            break;
        }
        if (w.due <= b.turn) earlier = true; // could kill and add a mark
    }
    const auto entry = b.turn + (b.actor == Side::black);
    for (int i = 0; i < b.mortar_count; ++i) {
        const auto &m = b.mortars[i];
        const int r = row(k.at)-row(m.anchor), c = col(k.at)-col(m.anchor);
        if (r < 0 || r > 1 || c < 0 || c > 1) continue;
        if (m.owner == k.side && m.landing <= entry) ++test.blasts;
        else if (m.landing <= b.turn+3 && may_pass(b,k)) ++test.blasts;
    }
    return test;
}

bool can_make_mark(const Board &b, Action a, const Piece &mover) {
    if (a.kind != Kind::move) return false;
    const auto *victim = b.at(a.to);
    if ((victim && victim->hp <= mover.power) || en_passant(b,mover,a.to)) return true;
    // An enemy shot can hit on landing, including the castling rook.
    const auto &p = b.pursuit;
    for (int i = 0; i < p.count; ++i)
        if (p.shots[i].owner != a.side &&
            ((p.shots[i].target == mover.id && mover.hp == 1 && p.shots[i].at == a.to) ||
             (king(mover.type) && std::abs(col(a.from)-col(a.to)) == 2))) return true;
    return false;
}
} // namespace

static bool charge_hits(const Board &b, const Piece &p, const Piece &k) {
    if (p.stunned || (!b.cooldowns_disabled && (p.cooldown || p.reset_pending))) return false;
    const int dr = row(k.at)-row(p.at), dc = col(k.at)-col(p.at);
    return (!dr || !dc) && std::abs(dr)+std::abs(dc) >= 3 &&
           charge_target(b,p.at,(dr>0)-(dr<0),(dc>0)-(dc<0)) == k.at;
}

WinScreen threatened(const Board &b) {
    if (b.choice.kind != Prompt::none || b.result != Result::ongoing) return {};
    for (int i = 0; i < b.count; ++i) {
        const Piece &k = b.pieces[i];
        if (k.side == b.actor || !king(k.type)) continue;
        const Piece *bull = nullptr;
        // A surviving Minotaur can deal repeated collateral damage
        // without moving again. Check for this before any direct hit.
        if (k.type == Type::minotaur || b.mortar_count || b.pursuit.count) {
            for (int j = 0; j < b.count; ++j) {
                const auto &p = b.pieces[j];
                if (p.type == Type::minotaur && p.side == b.actor) { bull = &p; break; }
            }
        }
        auto test = b.pursuit.present() || ((bull || k.type == Type::minotaur) && b.mortar_count)
                    ? hazards(b,k) : WinScreen{&k};
        // Without external damage only a direct attack on another
        // Minotaur can start an exchange. Our king must be next to
        // the other king already or able to Charge into contact.
        if (bull && bull->hp > 1 && (b.mortar_count || b.pursuit.count ||
            (!k.stunned && (attacks(b,*bull,k.at) || charge_hits(b,*bull,k))))) {
            test.rage = bull;
            return test;
        }
        const int bonus = test.blasts + (test.shot != nullptr);
        if (bonus >= k.hp) return test;
        for (int j = 0; j < b.count; ++j) {
            const Piece &p = b.pieces[j];
            if (p.side != b.actor) continue;
            // A newly launched mortar could land during an extended
            // pass sequence on an authored Cannon versus Wraith board.
            if (p.type == Type::cannon && (b.pursuit.present() || k.type == Type::minotaur) && may_pass(b,k)) {
                auto extended = test;
                extended.passes = true;
                return extended;
            }
            if (p.type == Type::minotaur && k.hp <= bonus+2 && charge_hits(b,p,k)) return test;
            // Preserve the ordinary Spike Burst screen. It intentionally
            // overestimates damage. The resolver establishes every win.
            const bool spike = p.type == Type::arakne && k.hp <= bonus+2 &&
                               (b.cooldowns_disabled || (!p.cooldown && !p.reset_pending));
            if ((p.power+bonus >= k.hp || spike) && attacks(b,p,k.at)) return test;
        }
        break;
    }
    return {};
}

bool candidate(const Board &b, Action a, const WinScreen &test) {
    if (test.passes) return true;
    const Piece &k = *test.target;
    const Piece &p = *b.at(a.from);
    if (test.rage) {
        if (!b.mortar_count && !b.pursuit.count) return a.to == k.at;
        // A nonlethal ordinary strike stays put. Conservatively keep
        // both possible squares. Only settlement can prove a win.
        auto adjacent = [&](Square at) {
            return std::max(std::abs(row(at)-row(k.at)),std::abs(col(at)-col(k.at))) <= 1;
        };
        if (adjacent(test.rage->at)) return true;
        if (p.id == test.rage->id &&
            adjacent(a.kind == Kind::ability ? charge_landing(b,a) : a.to)) return true;
    }
    int damage = test.blasts;
    if (a.to == k.at) {
        if (a.kind == Kind::move) damage += p.power;
        else if (p.type == Type::arakne || p.type == Type::minotaur) damage += 2;
    }
    if (damage >= k.hp) return true;
    if (!test.shot || damage+1 < k.hp) return false;
    if (a.kind == Kind::ability && p.type == Type::wraith &&
        b.pursuit.replacement(a.side) == test.shot) return false;
    return !test.needs_mark || can_make_mark(b,a,p);
}

OrderHints order_hints(const Board &b) {
    OrderHints hints;
    const auto &p = b.pursuit;
    for (int i = 0; i < p.count; ++i) {
        const auto &w = p.shots[i];
        if (w.owner == b.actor && w.due > b.turn) continue;
        const auto *target = b.find(w.target);
        if (!target || !king(target->type) || target->hp != 1) continue;
        if (w.owner != b.actor) {
            hints.contact = &w; // contact damage ignores the timer
            continue;
        }
        hints.impact = hazards(b,*target);
        const auto *old = p.replacement(b.actor);
        // Replacing another shot can also cost a win when only that
        // shot could create a missing mark. Existing chains remain eligible.
        hints.needs_earlier = old && old != &w && old->due <= b.turn && !connected(p,w.at,target->at);
    }
    return hints;
}

int priority(const Board &b, Action a, const OrderHints &hints) {
    // Separate ordering bands from search scores. Ordinary categories
    // reach 50000. Only the resolver can establish a terminal result.
    constexpr int band = 60000;
    const auto *danger = hints.contact;
    const auto *victim = b.at(a.to);
    if (victim && victim->type == Type::minotaur && !victim->stunned && victim->side != a.side) {
        const Piece &mover = *b.at(a.from);
        if (mover.type == Type::minotaur) {
            // Both kings will be adjacent. The king that took the
            // initial damage retaliates first. Ordering only.
            const int damage = a.kind == Kind::ability ? 2 : mover.power;
            if (damage && mover.hp <= victim->hp-damage) return -band;
        }
    }
    if (danger && a.id == danger->target) {
        const Piece &mover = *b.at(a.from);
        // A nonlethal strike stays put. Capturing the source first
        // removes the projectile. Skitter can return to its origin.
        if (a.kind == Kind::ability && mover.type == Type::minotaur &&
            charge_landing(b,a) == danger->at && !(victim && king(victim->type) && victim->hp <= 2)) return -band;
        const bool lands = a.kind == Kind::move ?
            (!victim || a.via != absent || (!king(victim->type) && victim->hp <= mover.power)) :
            (mover.type == Type::slime && !b.cargo(a.side).piece.id);
        if (a.via == danger->at || (lands && a.to == danger->at)) return -band;
    }
    int value = base_priority(b,a);
    if (hints.impact.target && !(hints.needs_earlier && a.kind == Kind::ability) &&
        candidate(b,a,hints.impact)) value += band;
    return value;
}

namespace {
// Placement is deterministic. Compute the rewards for a complete barrier
// once per prompt. The supported attack types only lose
// direct attacks when an empty square is occupied.
struct Rescue {
    std::array<int,64> bonus{};

    explicit Rescue(const Board &b) {
        const Piece &caller = *b.find(b.choice.caller);
        for (int i = 0; i < b.count; ++i) {
            const Piece &p = b.pieces[i];
            const bool royal = p.id == caller.id;
            if (p.side != caller.side || (!royal && p.type != Type::rook && p.type != Type::queen))
                continue;
            // Intersect the set of options that remove each direct attack.
            // A jump, contact attack or crossing rays can empty it.
            std::uint64_t barrier = 0;
            bool exposed = false;
            for (int j = 0; j < b.count; ++j) {
                const Piece &enemy = b.pieces[j];
                if (enemy.side == p.side || (royal && enemy.power < p.hp) || !attacks(b,enemy,p.at))
                    continue;
                std::uint64_t blocks = 0;
                for (int k = 0; k < b.choice.count; ++k) {
                    const Square to = b.choice.targets[k];
                    if (!geometry(b,enemy,enemy.at,p.at,to)) blocks |= std::uint64_t{1} << to;
                }
                barrier = exposed ? barrier & blocks : blocks;
                exposed = true;
                if (!barrier) break;
            }
            if (!barrier) continue;
            // No combination of other pieces on an 8x8 board can
            // outweigh the removal of all lethal attacks on our king.
            const int reward = royal ? 409600 : 400 * material(p.type);
            for (int k = 0; k < b.choice.count; ++k) {
                const Square to = b.choice.targets[k];
                if ((barrier >> to) & 1) bonus[to] += reward;
            }
        }
    }
};

int placement(const Board &b, Square to, const Rescue &rescue) {
    const Piece &p = *b.find(b.choice.caller);
    if (row(to) == (p.side == Side::white ? 0 : 7) || b.at(to)) return -10000000;
    int value = 100 + 2500*shields(b,p,to) + rescue.bonus[to];
    bool enemy = false, defended = false;
    for (int i = 0; i < b.count; ++i) {
        const Piece &other = b.pieces[i];
        if (other.side != p.side && other.type == Type::arakne &&
            std::max(std::abs(row(other.at)-row(to)),std::abs(col(other.at)-col(to))) <= 1 &&
            (b.cooldowns_disabled || (!other.cooldown && !other.reset_pending))) value -= 600;
        if (!attacks(b,other,to)) continue;
        if (other.side == p.side) defended = true;
        else enemy = true;
    }
    if (enemy && !defended) value -= 600;
    const int advance = p.side == Side::white ? 7-row(to) : row(to);
    return value + advance * 8 + (7 - std::abs(col(to)*2 - 7)) * 2;
}
} // namespace

double raise_score(const Board &b, Square to) {
    return placement(b,to,Rescue(b)) / 100.0;
}

namespace {
// Match the existing public choice policies. These are deterministic
// assumptions during search, not additional free turns or minimax proofs.
int advance(Side side, Square to) {
    return side == Side::white ? 7-row(to) : row(to);
}

double center(Square to) { return 3.5 - std::abs(col(to)-3.5); }

double pressure(const Board &b, Side side, Square to) {
    int net = 0;
    for (int i = 0; i < b.count; ++i) {
        const auto &p = b.pieces[i];
        if (attacks(b,p,to)) net += p.side == side ? -1 : 1;
    }
    return -0.9 * std::max(0,net);
}

Square release_square(const Board &b) {
    const auto &ch = b.choice;
    const auto &cargo = b.cargo(ch.owner).piece;
    double best = -1e9;
    Square pick = absent;
    for (int i = 0; i < ch.count; ++i) {
        const Square to = ch.targets[i];
        const int rank = advance(ch.owner,to);
        const double sign = cargo.side == ch.owner ? 1.0 : -0.35;
        double score = rank*0.10 + center(to)*0.04;
        score += sign * (rank*0.08 + center(to)*0.04) * std::min(material(cargo.type),5) / 3.0;
        score += pressure(b,ch.owner,to);
        if (score > best) {
            best = score;
            pick = to;
        }
    }
    return pick;
}

struct Placement {
    Square at = absent;
    double quiet{};
    const Piece *victims[2]{};
};

Placement placement(const Board &b, Side side, Square at) {
    Placement p;
    p.at = at;
    std::array<Square, 9> targets{};
    p.quiet = advance(side,at)*0.10 + center(at)*0.04;
    p.quiet += vacancies(b,at,targets)*0.08;
    p.quiet += pressure(b,side,at);
    const int next = row(at) + (side == Side::white ? -1 : 1);
    for (int i = 0; i < 2; ++i) {
        const int file = col(at) + 2*i-1;
        if (!inside(next,file)) continue;
        const Piece *victim = b.at(square(next,file));
        if (victim && victim->side != side) p.victims[i] = victim;
    }
    return p;
}

// Consider both pawns together. Each placement can shield the king or
// threaten a capture. Moving a shield can reopen the original attack.
Square split_square(const Board &b) {
    const Choice &ch = b.choice;
    const Piece &king_piece = *b.find(ch.caller);
    const auto &cargo = b.cargo(ch.owner);
    const bool next = ch.switched() ? b.actor == ch.owner : b.actor != ch.owner;
    const bool immediate = next && (!cargo.piece.id || cargo.turns > (ch.switched() ? 0 : 1));
    Placement previous;
    Board view = b;
    if (ch.previous != absent && b.at(ch.previous)) {
        previous = placement(b,ch.owner,ch.previous);
        view.cells[ch.previous] = 0;
    }
    std::array<const Piece *,64> threats{};
    int n = 0;
    for (int i = 0; i < b.count; ++i) {
        const Piece &p = b.pieces[i];
        if (p.side != ch.owner && attacks(view,p,king_piece.at)) threats[n++] = &p;
    }
    auto protection = [&](const Piece *removed) {
        double score = 0;
        for (int i = 0; i < n; ++i) {
            const Piece &p = *threats[i];
            if (&p != removed && attacks(view,p,king_piece.at))
                score -= p.power < king_piece.hp ? 12 : 100;
        }
        return score;
    };
    // Keep the original stationary shield or immediate tactical answer
    // when possible. Only compare escapes if those options all fail.
    const bool flight = immediate && king_piece.hp == 1 && !king_piece.stunned && n &&
                        !b.queued && !b.mortar_count && !b.pursuit.count &&
                        !b.stored[0].piece.id && !b.stored[1].piece.id;
    auto has_exit = [&]() {
        const Square at = king_piece.at;
        const Byte saved = view.cells[at];
        view.cells[at] = 0;
        bool found = false;
        for (int dy=-1;dy<=1 && !found;++dy) for (int dx=-1;dx<=1;++dx) {
            if ((!dy && !dx) || !inside(row(at)+dy,col(at)+dx)) continue;
            const Square to = square(row(at)+dy,col(at)+dx);
            if (view.at(to)) continue;
            bool safe = true;
            for (int i=0;i<view.count;++i) {
                const Piece &p = view.pieces[i];
                if (p.side != ch.owner && attacks(view,p,to)) { safe = false; break; }
            }
            if (safe) { found = true; break; }
        }
        view.cells[at] = saved;
        return found;
    };
    double flight_score = -1e9;
    Square exit = absent;
    bool wins = false;
    auto score = [&](const Placement &a, const Placement &other) {
        // Ray tests only need occupancy. Use the carrier's nonzero cell
        // for each blocker; never generate moves from this projection.
        const Byte occupied = b.cells[king_piece.at];
        view.cells[a.at] = occupied;
        if (other.at != absent) view.cells[other.at] = occupied;
        double best = protection(nullptr), threat = 0;
        for (const Placement *option : {&a,&other}) {
            for (const Piece *victim : option->victims) {
                if (!victim) continue;
                const bool capture = victim->hp <= 1;
                if (capture && king(victim->type)) wins = true;
                double value = material(victim->type);
                if (!capture) value *= 0.25/victim->hp;
                if (king(victim->type)) value = capture ? 1000 : 12;
                threat = std::max(threat,std::min(9.0,value));
                if (!immediate) continue;
                if (capture) {
                    view.cells[option->at] = 0;
                    if (advance(ch.owner,victim->at) == 7) view.cells[victim->at] = 0;
                }
                best = std::max(best,protection(capture ? victim : nullptr) + value);
                view.cells[option->at] = occupied;
                view.cells[victim->at] = b.cells[victim->at];
            }
        }
        const double value = best + threat*(immediate ? 0.02 : 0.15) + 0.1*(a.quiet + other.quiet);
        if (flight && !wins && value < -50.0 && value > flight_score && has_exit()) {
            flight_score = value;
            exit = a.at;
        }
        view.cells[a.at] = 0;
        if (other.at != absent) view.cells[other.at] = 0;
        return value;
    };

    std::array<Placement,8> options{};
    int count = 0;
    for (int i = 0; i < ch.count; ++i)
        if (advance(ch.owner,ch.targets[i]) != 7)
            options[count++] = placement(b,ch.owner,ch.targets[i]);
    Square pick = ch.targets[0]; // All placements may be on the terminal rank.
    double best = -1e9;
    const bool pair = ch.remaining > 1 && count > 1;
    for (int i = 0; i < count; ++i) {
        for (int j = i+1; j < (pair ? count : i+2); ++j) {
            const double value = score(options[i],pair ? options[j] : previous);
            if (value > best) {
                best = value;
                pick = options[i].at;
            }
        }
    }
    // A lethal direct attack is -100. The strongest nonwinning
    // pawn capture is worth at most 12, plus small placement terms.
    return !wins && exit != absent && best < -50.0 ? exit : pick;
}
} // namespace

Command policy(const Board &b) {
    Command cmd;
    cmd.answer = b.choice.kind;
    cmd.selection = Type::queen;
    if (cmd.answer == Prompt::split) cmd.target = split_square(b);
    if (cmd.answer == Prompt::release) cmd.target = release_square(b);
    if (cmd.answer == Prompt::grant) {
        const auto &p = *b.find(b.choice.recipient);
        // Ties in the backend are broken lexicographically.
        int best = -2;
        for (Type option : {Type::bishop, Type::knight, Type::pawn, Type::rook}) {
            const int score = grant_score(b,p,option);
            if (score > best) {
                best = score;
                cmd.selection = option;
            }
        }
    }
    if (cmd.answer == Prompt::raise_dead) {
        const Rescue rescue(b);
        int best = -10000001;
        for (int i = 0; i < b.choice.count; ++i) {
            const Square to = b.choice.targets[i];
            const int value = placement(b,to,rescue);
            if (value > best) {
                best = value;
                cmd.target = to;
            }
        }
    }
    return cmd;
}
} // namespace dupre
