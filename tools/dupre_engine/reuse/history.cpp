// Force the same memo address, independent of the hashing implementation.
#include "memo.hpp"
#include <cassert>
#include <cstdlib>
#include <iostream>
using namespace dupre;

int main() {
    memo::Table table;
    Memo stats;
    Line line{99};
    line.count = 1;
    int guards=0, shared=0, captures=0;
    for (Side side : {Side::white,Side::black}) {
        const auto enemy = side==Side::white ? Side::black : Side::white;
        const int y = side==Side::white ? 3 : 4;
        Board b{};
        b.actor = side;
        auto put = [&](Type t,Side color,Square loc) {
            Piece p{};
            p.id = ++b.count;
            p.at = loc;
            p.type = t;
            p.moved = true;
            p.side = color;
            p.hp = p.power = p.max_hp = 1;
            b.cells[loc] = b.count;
            b.pieces[b.count-1] = p;
        };
        put(Type::classic,Side::white,60);
        put(Type::classic,Side::black,4);
        put(Type::pawn,side,square(y,3));
        put(Type::pawn,enemy,square(y,4));
        Actions ordinary;
        generate(b,ordinary);
        auto stored = [&](const Board &p){ table.store(42,p,3,3,Bound::exact,line,stats); };
        auto available = [&](const Board &p){ return bool(table.read(42,p,3,3,-200,200,stats)); };
        for (int from=0;from<64;++from) {
            for (int to=0;to<64;++to) {
                Board n = b;
                n.last = {4,Type::pawn,enemy,Square(from),Square(to)};
                bool crossing = std::abs(from/8-to/8)==2;
                stored(b);
                assert(available(n) == !crossing);
                stored(n);
                assert(available(b) == !crossing && available(n));
                Board stale = n;
                stale.last.id = 81;
                assert(available(stale) == !crossing);
                Actions options;
                generate(n,options);
                if (!crossing) {
                    ++shared;
                    assert(ordinary==options);
                } else {
                    ++guards;
                    if (to==square(y,4)) {
                        assert(options.size()==ordinary.size()+1);
                        ++captures;
                        generate(stale,options);
                        assert(options==ordinary);
                    }
                }
            }
        }
    }
    assert(shared+guards==2*64*64 && guards==1536 && captures==32);
    std::cout << "{\"guarded\":" << guards << ",\"shared\":" << shared
              << ",\"captures\":" << captures << "}\n";
}
