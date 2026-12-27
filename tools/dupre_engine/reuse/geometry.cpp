// Direct comparison of the old and replacement functions in one
// process, without relying on search to produce individual squares.
#include <judgment.hpp>
#include <algorithm>
#include <cassert>
#include <iostream>

namespace dupre {
#include "prior.inc"
#include "geometry.inc"
}

int main() {
    using namespace dupre;
    Board b{};
    int total=0;
    for (Side side : {Side::white,Side::black}) {
        Piece p;
        p.side=side;
        for (unsigned kind=0;kind<=unsigned(Type::minotaur);++kind)
            for (Square a=0;a<64;++a)
                for (Square d=0;d<64;++d) {
                    p.type=static_cast<Type>(kind);
                    const auto check=[&](Square block) {
                        const bool before=prior(b,p,p.type,a,d,block);
                        assert(before==reaches(b,p,p.type,a,d,block));
                        ++total;
                    };
                    p.at=a;
                    check(absent);
                    for (Square i=0;i<64;++i) {
                        check(i);
                        b.cells[i]=1;
                        check(absent);
                        p.at=i; // projected off the ray
                        check(absent);
                        check(i); // newly placed blocker on that ray
                        p.at=a;
                        b.cells[i]=0;
                    }
                }
    }
    std::cout<<total<<std::endl;
}
