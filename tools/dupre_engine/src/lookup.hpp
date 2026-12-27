#pragma once

#include "classic.hpp"
#include "values.hpp"
#include <algorithm>
#include <utility>

namespace dupre::ending {
// Compress only genuine symmetries. A pawn keeps its rank. A rook
// with castling rights keeps its side because the king starts on e.
inline Value lookup(Key key) {
    if (key >= count) return invalid;
    const int band = key / strip;
    const int turn = key % 2;
    if (band == 0) return data[key];
    int a = key / 128 % 64, b = key / 2 % 64;
    if (band >= 313) {
        if (a != 60) return invalid;
        return data[69 * strip + (band-313) * 128 + b*2 + turn];
    }
    int canonical;
    if (band >= 257) {
        if ((band-257)%8 >= 4) { a ^= 7; b ^= 7; }
        canonical = 41 + (band-257)/8*4 + std::min((band-257)%8,7-(band-257)%8);
    } else {
        int r = (band-1)/8%8, c = (band-1)%8;
        if (r > 3) { r = 7-r; a ^= 56; b ^= 56; }
        if (c > 3) { c = 7-c; a ^= 7; b ^= 7; }
        if (r < c) {
            std::swap(r,c);
            a = (a%8)*8+a/8;
            b = (b%8)*8+b/8;
        }
        canonical = 1 + (band-1)/64*10 + r*(r+1)/2 + c;
    }
    return data[canonical * strip + (64*a+b)*2 + turn];
}

inline int distance_score(int n) {
    return n>0 ? 1000000-n : n<0 ? -1000000-n : 0;
}
} // namespace dupre::ending
