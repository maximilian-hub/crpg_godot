// Only a two-rank record can affect en passant, including after a
// nonmoving ability. Retain both records in full whenever either
// could matter. The original history remains in both boards.
inline bool relevant(const History &h) {
    if (h.from >= absent || h.to >= absent) return !strict(h,History{});
    const int gap = row(h.to)-row(h.from);
    return gap == 2 || gap == -2;
}

inline bool interchangeable(const History &a, const History &b) {
    return (!relevant(a) && !relevant(b)) || strict(a,b);
}
