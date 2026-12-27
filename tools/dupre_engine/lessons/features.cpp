// The input consists of projected quiet positions, with ranks already
// oriented from the first player's perspective. No labels enter this tool.
#include "features.hpp"
#include <iostream>

using namespace dupre;
using namespace dupre::lesson;

int main() {
    constexpr Type types[] = {Type::pawn,Type::knight,Type::bishop,Type::rook,Type::queen};
    for (int v : scales) std::cout << v << ' ';
    std::cout << '\n';
    int a,b,c,d,x,y;
    while (std::cin>>a>>b>>c>>d>>x>>y) {
        if (std::min({a,b,c,d,x,y})<0 || std::max({a,b,c,d})>=64 ||
            std::max(x,y)>=5 || a==b || a==c || a==d || b==c || b==d || c==d) return 2;
        Position p{{a,c,types[x]},{b,d,types[y]}};
        Position mirror{{a^7,c^7,types[x]},{b^7,d^7,types[y]}};
        auto v=measure(p);
        if (v!=measure(mirror)) return 3;
        for (std::size_t i=0; i<v.size(); ++i) {
            if (std::abs(v[i])>scales[i]) return 4;
            std::cout << v[i] << ' ';
        }
        std::cout << '\n';
    }
    return std::cin.eof() ? 0 : 5;
}
