// Exercise equality after a forced index AND tag conflict. An index or
// tag alone is never a reason to reuse a score from a previous visit.
#include "memo.hpp"
#include <cassert>
#include <iostream>

using namespace dupre;

int main() {
    using memo::Table;
    Board b;
    b.count=1;
    b.cells[0]=1;
    b.pieces[0].id=1;
    b.pieces[0].hp=1;
    Line line{17};
    line.count=1;
    line.moves[0].action.id=1;
    Memo m;
    Table table;
    assert(!Table::eligible(0,7,5000) && !Table::eligible(1,5,5000));
    assert(!Table::eligible(2,0,5000) && !Table::eligible(2,3,4095));
    assert(Table::eligible(2,3,4096));
    auto tag=memo::address(b,2,3);
    auto read=[&](const Board &p,int lo,int hi){ return table.read(tag,p,2,3,lo,hi,m); };
    assert(!read(b,0,1) && !m.bytes);
    table.store(tag,b,2,3,Bound::upper,line,m);
    assert(!read(b,16,17) && read(b,17,18));
    table.store(tag,b,2,3,Bound::lower,line,m);
    assert(read(b,16,17) && !read(b,17,18));
    table.store(tag,b,2,3,Bound::exact,line,m);
    assert(read(b,-100,100)->line.moves[0].action.id==1);
    assert(!table.read(tag,b,3,3,-100,100,m) && !table.read(tag,b,2,4,-100,100,m));
    int mutations=0;
    auto reject=[&](auto change) {
        Board different=b;
        change(different);
        assert(!read(different,-100,100));
        table.store(tag,different,2,3,Bound::exact,line,m);
        assert(!read(b,-100,100));
        table.store(tag,b,2,3,Bound::exact,line,m);
        ++mutations;
    };
    reject([](Board &p){ p.actor=Side::black; });
    reject([](Board &p){ p.last.from=3; });
    reject([](Board &p){ p.last.id=5; });
    reject([](Board &p){ p.last.side=Side::black; });
    reject([](Board &p){ p.last.type=Type::wraith; });
    reject([](Board &p){ p.last.to=7; });
    reject([](Board &p){ p.streams[0]=123; });
    reject([](Board &p){ p.stored[1].piece.id=9; });
    reject([](Board &p){ p.pieces[0].id=2; });
    reject([](Board &p){ p.pieces[0].hp=2; });
    reject([](Board &p){ p.next_id++; });
    reject([](Board &p){ p.sequence++; });
    reject([](Board &p){ p.pieces[0].stunned=true; });
    reject([](Board &p){ p.pieces[0].grants[0]=Type::rook; p.pieces[0].grant_count=1; });
    reject([](Board &p){ p.pursuit.marks[14]=6; });
    reject([](Board &p){ p.mortar_count++; });
    reject([](Board &p){ p.pursuit.count++; });
    reject([](Board &p){ p.passes=1; });
    reject([](Board &p){ p.queued=1; });
    reject([](Board &p){ p.choice.kind=Prompt::split; });
    // A new tag can point at the same slot, without growing storage.
    assert(!table.read(tag+Table::capacity,b,2,3,-100,100,m));
    const auto bytes=m.bytes;
    for (int i=1;i<=2*Table::capacity;++i) {
        table.store(tag+i,b,2,3,Bound::exact,line,m);
        assert(table.read(tag+i,b,2,3,0,1,m));
    }
    assert(!read(b,0,1) && m.filled==Table::capacity && m.bytes==bytes);
    assert(m.lower==1 && m.upper==1 && m.exact==1+2*Table::capacity);
    Table unrelated;
    assert(!unrelated.read(tag,b,2,3,0,1,m));
    std::cout << "{\"mutations\":" << mutations << ",\"slots\":" << m.filled << ",\"bytes\":" << bytes << "}\n";
}
