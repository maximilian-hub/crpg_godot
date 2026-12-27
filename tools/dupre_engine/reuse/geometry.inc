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
