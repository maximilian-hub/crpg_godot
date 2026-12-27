#pragma once

// Offline search for a *positive* strategy. Only the attacker is selective.
// Failure, a timeout and survival through a horizon are three different things.
#include "judgment.hpp"
#include "memo.hpp"
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <optional>

namespace dupre::forcing {
using Clock = std::chrono::steady_clock;
constexpr int maximum = 24;
enum class Verdict { candidate, unknown, limit, interrupted, unsupported };

struct Limits {
    int depth, work;
    Clock::time_point deadline = Clock::time_point::max();
    const std::atomic<bool> *cancel = nullptr;
    bool reuse = true;
    bool wide = false;
};

struct Result {
    Verdict verdict = Verdict::unknown;
    int work{}, nodes{}, prompts{}, examined{}, excluded{}, deepest{}, hits{};
    std::vector<int> tokens{};
};

namespace detail {
struct Visit { int index, priority; };
struct Span { std::size_t begin, end; };

// A failed search only means no certificate was found by this policy.
// Never return a win from the table. Every successful path must produce
// all of its own commands in game order for the independent referee.
struct Failed {
    struct Row { Board board; int left; };
    static constexpr int capacity = 4096;
    std::vector<int> index;
    std::vector<Row> saved;

    bool has(int slot, const Board &b, int left) const {
        if (index.empty() || !index[slot]) return false;
        const auto &r = saved[index[slot]-1];
        return r.left == left && memo::interchangeable(r.board.last,b.last) &&
               memo::same_except_history(r.board,b);
    }
    void put(int slot, const Board &b, int left) {
        if (slot < 0) return;
        if (index.empty()) {
            index.resize(capacity);
            saved.reserve(capacity);
        }
        if (!index[slot]) {
            saved.push_back({b,left});
            index[slot] = int(saved.size());
        } else saved[index[slot]-1] = {b,left};
    }
};

inline int options(const Choice &c) {
    if (c.kind == Prompt::promotion) return promotions.size();
    if (c.kind == Prompt::grant) return grant_options.size();
    return c.count;
}

inline Command select(const Choice &c, int n) {
    Command result{};
    result.answer = c.kind;
    if (c.kind == Prompt::promotion) result.selection = promotions.at(n);
    else if (c.kind == Prompt::grant) result.selection = grant_options.at(n);
    else result.target = c.targets.at(n);
    return result;
}

struct Solver {
    const Board &initial;
    const IdSupply &ids;
    Limits limits;
    Result result{};
    std::array<std::optional<Action>,maximum> earlier{};
    Failed failed{};

    void poll() const {
        if ((limits.cancel && limits.cancel->load(std::memory_order_relaxed)) ||
            (limits.deadline != Clock::time_point::max() && Clock::now() >= limits.deadline))
            throw Verdict::interrupted;
    }

    // A projected attack can be blocked, answered by an ability or invalidated
    // by settlement. Such an estimate can only propose a branch to try.
    int priority(const Board &b, Board &sketch, const Action &a, const Piece &enemy,
                 const WinScreen &screen, int ply, bool pick) const {
        const auto &mover = *b.at(a.from);
        const auto *victim = b.at(a.to);
        if (screen.target && candidate(b,a,screen)) return a.to == enemy.at ? 120 : 110;
        if (pick && ply+1 == limits.depth) return -1;
        int bonus = earlier[ply] && *earlier[ply] == a ? 15 : 0;
        if (a.to == enemy.at) return 70+bonus;
        if (!pick) {
            if (king(mover.type)) return 9+bonus;
            return bonus + (victim && victim->side != b.actor ? 5 : 0);
        }
        if (a.kind == Kind::move) {
            if (mover.type == Type::pawn && (row(a.to)==0 || row(a.to)==7)) return 28+bonus;
            // Vacating a square can uncover an attack by a different piece,
            // or let the mover attack back through its old square. This cheap
            // projection deliberately leaves castling, en passant, damage and
            // variant effects to the full resolver below.
            auto &projected = sketch.pieces[b.cells[a.from]-1];
            sketch.cells[a.from] = 0;
            sketch.cells[a.to] = b.cells[a.from];
            projected.at = a.to;
            bool check = false;
            for (int i=0;i<sketch.count && !check;++i) {
                const auto &p = sketch.pieces[i];
                if (p.side == b.actor) check = attacks(sketch,p,enemy.at);
            }
            projected.at = a.from;
            sketch.cells[a.to] = b.cells[a.to];
            sketch.cells[a.from] = b.cells[a.from];
            if (check) return bonus + (victim ? 30 : 20);
        }
        return limits.wide ? bonus + (victim && victim->side != b.actor ? 4 : 0) : -1;
    }

    bool visit(const Board &b, int ply, int commands) {
        auto &tokens = result.tokens;
        const bool primary = b.choice.kind == Prompt::none;
        result.deepest = std::max(result.deepest,ply);
        if (primary && b.result != dupre::Result::ongoing) return won(b.result,initial.actor);
        if (primary && ply == limits.depth) return false;
        if (commands >= 128 || tokens.size() >= 2000000) throw Verdict::limit;
        ++result.nodes;
        if (!(result.nodes % 32)) poll();
        const int left = limits.depth - ply;
        int slot = -1;
        if (primary && limits.reuse && ply >= 2 && left >= 2 && result.work >= 512) {
            slot = int(memo::address(b,ply,left)%Failed::capacity);
            if (failed.has(slot,b,left)) {
                ++result.hits;
                return false;
            }
        }
        const bool pick = (primary ? b.actor : b.choice.owner) == initial.actor;
        Actions legal;
        if (primary) generate(b,legal);
        const int n = primary ? int(legal.size()) : options(b.choice);
        if (!n) throw Verdict::unsupported;
        std::vector<Visit> visits;
        visits.reserve(n);
        if (primary) {
            const Piece *enemy = nullptr;
            for (int i=0; i<b.count; ++i) {
                const auto &p = b.pieces[i];
                if (p.side != b.actor && king(p.type)) enemy = &p;
            }
            if (!enemy) throw Verdict::unsupported;
            const auto screen = threatened(b);
            Board sketch = b;
            for (int i=0;i<n;++i) {
                int value = priority(b,sketch,legal[i],*enemy,screen,ply,pick);
                if (value >= 0) visits.push_back({i,value});
                else ++result.excluded;
            }
            result.examined += n;
            std::stable_sort(visits.begin(),visits.end(),[](Visit a, Visit c){return a.priority>c.priority;});
        } else {
            for (int i=0;i<n;++i) visits.push_back({i,0});
        }
        if (!pick && int(visits.size())!=n) throw Verdict::unsupported;
        const auto start = tokens.size();
        tokens.push_back(-n);
        std::vector<Span> ranges;
        if (!pick && primary) ranges.resize(n);
        for (const auto v : visits) {
            if (result.work >= limits.work) throw Verdict::limit;
            ++result.work;
            if (!primary) ++result.prompts;
            const auto first = tokens.size();
            const auto child = primary ? dupre::detail::resolve_generated(b,legal[v.index],ids) :
                                         resolve(b,select(b.choice,v.index),ids);
            if ((child.status!=Status::pending && child.status!=Status::completed) ||
                child.state.streams!=initial.streams) throw Verdict::unsupported;
            bool success = visit(child.state,ply+int(primary),commands+1);
            if (success && pick) {
                if (primary) earlier[ply] = legal[v.index];
                tokens[start] = v.index+1;
                return true;
            }
            if (!success && !pick) {
                if (primary) earlier[ply] = legal[v.index];
                tokens.resize(start);
                failed.put(slot,b,left);
                return false;
            }
            if (!pick && primary) ranges[v.index] = {first,tokens.size()};
        }
        if (pick) {
            tokens.resize(start);
            failed.put(slot,b,left);
            return false;
        }
        // The game verifies all defenses in its own legal order.
        if (primary) {
            std::vector<int> ordered;
            ordered.reserve(tokens.size()-start-1);
            for (const auto &span : ranges)
                ordered.insert(ordered.end(),tokens.begin()+span.begin,tokens.begin()+span.end);
            if (ordered.size()!=tokens.size()-start-1) throw Verdict::unsupported;
            std::copy(ordered.begin(),ordered.end(),tokens.begin()+start+1);
        }
        return true;
    }
};
}

inline Result prove(const Board &root, const IdSupply &ids, Limits limits) {
    detail::Solver s{root,ids,limits};
    try {
        if (limits.depth < 1 || limits.depth > maximum || limits.work < 0 || limits.work > 10000000 ||
            root.result != dupre::Result::ongoing || root.choice.kind != Prompt::none)
            throw Verdict::unsupported;
        s.poll();
        if (s.visit(root,0,0)) s.result.verdict = Verdict::candidate;
        s.poll();
    } catch (Verdict code) {
        s.result.verdict = code;
    }
    if (s.result.verdict != Verdict::candidate) s.result.tokens.clear();
    return std::move(s.result);
}
}
