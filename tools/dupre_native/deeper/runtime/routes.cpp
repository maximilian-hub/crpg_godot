// Exercise the external command path on valid and corrupted routes, and
// compare the generated-only search path with the checked, eventful one.
// The Python harness compares the entire output stream with the prior build.
#include "search_json.hpp"
#include <cassert>
#include <cstring>
#include <iostream>
#include <iterator>

using namespace dupre;
namespace {
int boards = 0, roots = 0, rejected = 0, pending = 0, refused = 0;
std::string details(wire::Snapshot &s, const Board &board) {
    s.board = board;
    assert(has_action(board) == [&] {
        Actions legal;
        generate(board,legal);
        return !legal.empty();
    }());
    return wire::print(wire::encode(s,true));
}

void bad(const Board &b, Command cmd, const IdSupply &ids, wire::Snapshot &s, const std::string &before) {
    Events events{{"sentinel",{}}};
    auto step = resolve(b,cmd,ids,&events);
    assert(events.empty() && step.status == Status::rejected);
    assert(details(s,step.state) == before);
    ++rejected;
}

void inspect(wire::Snapshot s) {
    s.include_order = true;
    const auto ids = wire::reserve_ids(s,64);
    const Board parent = s.board;
    const auto before = details(s,parent);
    unsigned char memory[sizeof(Board)];
    std::memcpy(memory,&parent,sizeof memory);
    Actions legal;
    generate(parent,legal);
    assert(!legal.empty());
    ++boards;
    std::cout << wire::print(wire::descriptors(s,legal)) << '\n';
    for (Action a : legal) {
        assert(dupre::legal(parent,a));
        for (int field = 0; field < 5; ++field) {
            Action invalid = a;
            switch (field) {
            case 0: invalid.id = 0; break;
            case 1: invalid.from = absent; break;
            case 2: invalid.to = absent; break;
            case 3: invalid.side = a.side == Side::white ? Side::black : Side::white; break;
            case 4: invalid.via = absent+1; break;
            }
            bad(parent,Command{invalid},ids,s,before);
        }
        Events events;
        auto checked = resolve(parent,Command{a},ids,&events);
        assert(checked.status != Status::rejected);
#ifdef DUPRE_CHECK_GENERATED
        auto quiet = detail::resolve_generated(parent,a,ids);
#else
        auto quiet = resolve(parent,Command{a},ids);
#endif
        assert(quiet.status == checked.status && !std::memcmp(memory,&parent,sizeof memory));
        const auto after = details(s,checked.state);
        assert(details(s,quiet.state) == after);
        if (checked.status == Status::pending) {
            ++pending;
            // Cannot move another piece or supply an out-of-range response.
            bad(checked.state,Command{a},ids,s,after);
            bad(checked.state,Command{{},checked.state.choice.kind,Type::classic,absent},ids,s,after);
        } else if (checked.status == Status::unsupported) {
            assert(after == before && events.empty());
            ++refused;
        }
        std::cout << static_cast<int>(checked.status) << ' ' << after << '\n'
                  << wire::print(wire::trace(s,events)) << '\n';
        ++roots;
    }
}
} // namespace

int main() {
    const auto input = wire::parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    const cJSON *p = nullptr;
    cJSON_ArrayForEach(p,input.get()) inspect(wire::decode(p,false));
    std::cerr << "{\"boards\":" << boards << ",\"roots\":" << roots << ",\"rejected\":" << rejected
              << ",\"pending\":" << pending << ",\"unsupported\":" << refused << "}\n";
}
