// Retrograde solution of the closed, one-extra-piece Classic subgame.
// The graph is produced by the real engine, including underpromotion.
#include "classic.hpp"
#include "resolve.hpp"
#include <algorithm>
#include <array>
#include <fstream>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

namespace dupre::ending {
namespace {
using Table = std::vector<Value>;
constexpr IdSupply ids{4,4,1,0};
constexpr int valid_count = 2*64*63 + 312*2*63*62 + 2*2*62;

void check(bool ok, const char *message) {
    if (!ok) throw std::logic_error(message);
}

void place(Board &b, Side side, int sq, Type type, bool moved) {
    Piece &p = b.pieces[b.count];
    p.id = ++b.count;
    p.type = type;
    p.side = side;
    p.at = static_cast<Square>(sq);
    p.moved = moved;
    p.hp = p.max_hp = p.power = 1;
    b.cells[p.at] = b.count;
}

bool decode(Key key, Board &b, bool flip) {
    const int band = key / strip;
    const int a = key / 128 % 64, d = key / 2 % 64;
    const int mask = flip ? 56 : 0;
    if (a == d || (band >= 313 && a != 60)) return false;
    const Side own = flip ? Side::black : Side::white;
    const Side other = flip ? Side::white : Side::black;
    b.actor = key % 2 ? other : own;
    b.turn = 1;
    b.next_id = ids.first;
    place(b,own,a^mask,Type::classic,band < 313);
    place(b,other,d^mask,Type::classic,true);
    if (!band) return true;
    int sq = (band-1)%64;
    Type type = promotions[((band-1)/64)%4];
    if (band >= 313) {
        sq = band == 313 ? 56 : 63;
        type = Type::rook;
    } else if (band >= 257) {
        sq = band >= 305 ? 48 + band-305 : 8 + band-257;
        type = Type::pawn;
    }
    if (sq == a || sq == d) return false;
    place(b,own,sq^mask,type,band < 305);
    return true;
}

template<bool checked, class Emit>
void edges(const Board &b, Actions &moves, Emit emit) {
    moves.clear();
    generate(b,moves);
    check(!moves.empty(),"Forced pass outside closed family");
    const auto finish = [&](const Step &s) {
        check(s.status == Status::completed,"Unexpected interruption");
        if (s.state.result != Result::ongoing) {
            const auto winner = b.actor == Side::white ? Result::white : Result::black;
            check(s.state.result == winner,"Non-capture terminal");
            emit(count);
        } else {
            check(s.state.actor != b.actor,"Unexpected retained turn");
            const auto child = index(s.state);
            check(child < count,"Exit from solved domain");
            emit(child);
        }
    };
    for (Action a : moves) {
        const Step s = checked ? resolve(b,Command{a},ids) : detail::resolve_generated(b,a,ids);
        if (s.status == Status::pending) {
            check(s.state.choice.kind == Prompt::promotion && s.state.choice.owner == b.actor,
                  "Unexpected choice");
            for (Type t : promotions) finish(resolve(s.state,Command{{},Prompt::promotion,t},ids));
        } else finish(s);
    }
}

Table solve() {
    // Store incoming edges contiguously. For unresolved states keep the
    // number of replies that have not yet been proved to lose.
    Table table(count,invalid);
    std::vector<Byte> remaining(count);
    std::vector<Key> offset(count+1), queue;
    Actions buf;
    int total = 0;
    for (Key i = 0; i < count; ++i) {
        Board b{};
        if (!decode(i,b,false)) continue;
        check(index(b)==i,"Key round trip");
        ++total;
        table[i] = 0;
        edges<false>(b,buf,[&](Key child) {
            if (child == count) table[i] = 1;
            else ++offset[child+1];
            check(++remaining[i] < 64,"Branch count overflow");
        });
        if (table[i]) queue.push_back(i);
    }
    check(total == valid_count,"Missing positions");
    std::partial_sum(offset.begin(),offset.end(),offset.begin());
    std::vector<Key> parents(offset.back());
    std::cout << "states " << total << " edges " << parents.size() << " seeds " << queue.size() << std::endl;
    auto cursor = offset;
    for (Key i = 0; i < count; ++i) {
        if (table[i]==invalid) continue;
        Board b{};
        check(decode(i,b,false),"Invalid key");
        edges<false>(b,buf,[&](Key child) {
            if (child != count) parents[cursor[child]++] = i;
        });
    }
    for (Key i=0;i<count;++i) check(cursor[i]==offset[i+1],"Lost predecessor");
    // FIFO is in distance order. A first winning continuation gives
    // the fastest victory. The last losing continuation sets resistance.
    int previous = 0;
    for (std::size_t i=0;i<queue.size();++i) {
        const auto child = queue[i];
        const int value = table[child], distance = std::abs(value);
        check(distance >= previous && distance < 127,"Distance overflow or order");
        previous = distance;
        for (Key j=offset[child]; j<offset[child+1]; ++j) {
            const Key parent = parents[j];
            if (table[parent]) continue;
            if (value < 0) table[parent] = distance+1;
            else if (--remaining[parent] == 0) table[parent] = -distance-1;
            else continue;
            queue.push_back(parent);
        }
    }
    std::cout << "resolved " << queue.size() << " longest " << previous << std::endl;
    return table;
}

// A separate forward check uses the full submission validator. At an
// unresolved node it demands a non-losing option and excludes a win.
void verify(const Table &t, bool flip) {
    Actions moves;
    int total=0,edges_checked=0;
    std::array<int,256> hist{};
    for (Key i=0;i<count;++i) {
        Board b{};
        if (!decode(i,b,flip)) {
            check(t[i]==invalid,"Overlapping or impossible key");
            continue;
        }
        const auto at = index(b);
        // With no extra piece the polarity is arbitrary. Swapping
        // colors and reversing ranks preserves the result.
        check(at<count && (at==i || i<strip) && t[i]==t[at],"Unstable orientation");
        int win = 128, loss = 0;
        bool hold = false;
        edges<true>(b,moves,[&](Key child) {
            ++edges_checked;
            if (child==count) { win=1; return; }
            const int value = t[child];
            check(value!=invalid,"Invalid successor");
            if (value<0) win=std::min(win,1-value);
            else if (!value) hold=true;
            else loss=std::max(loss,value+1);
        });
        const int wanted = win<128 ? win : hold ? 0 : -loss;
        check(t[i]!=invalid && t[i]==wanted,"Wrong outcome or distance");
        ++hist[128+wanted];
        ++total;
    }
    check(total==valid_count,"Checked the wrong number of states");
    std::cout << (flip ? "black" : "white") << " " << total << " " << edges_checked;
    for (int i=0;i<256;++i) if (hist[i]) std::cout << " " << i-128 << ":" << hist[i];
    std::cout << std::endl;
}
} // namespace
} // namespace dupre::ending

int main(int argc,char **argv) {
    using namespace dupre::ending;
    try {
        check(argc == 3,"Expected solve or verify, and a table path");
        const std::string cmd = argv[1];
        if (cmd=="solve") {
            auto t = solve();
            check(!std::ifstream(argv[2]),"Existing output");
            std::ofstream dst(argv[2],std::ios::binary);
            dst.write(reinterpret_cast<const char *>(t.data()),count);
            dst.close();
            check(dst.good(),"Could not save table");
        } else {
            check(cmd=="verify","Expected solve or verify");
            Table t(count);
            std::ifstream src(argv[2],std::ios::binary);
            src.read(reinterpret_cast<char *>(t.data()),count);
            check(src.gcount()==count && src.peek()==EOF,"Incorrect table size");
            verify(t,false);
            verify(t,true);
        }
    } catch (const std::exception &exc) {
        std::cerr << exc.what() << std::endl;
        return 1;
    }
}
