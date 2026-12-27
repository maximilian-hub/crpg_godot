// Fresh generated primaries only. A descendant uses a different slot even
// when the same player keeps the turn. Prompts and public submissions take
// the original full copy path. The caller cannot use an unsupported result.
void detail::generated_into(Step &out, const Board &parent, Action route, const IdSupply &ids) {
    static_assert(std::is_standard_layout_v<Board> && std::is_trivially_copyable_v<Board>);
    static_assert(offsetof(Board,pieces) + 64*sizeof(Piece) == sizeof(Board));
    if (parent.count > parent.pieces.size() || &out.state == &parent)
        throw std::logic_error("invalid search scratch");
#if defined(DUPRE_CHECK_GENERATED)
    if (!legal(parent,route)) throw std::logic_error("Ungenerated search action");
    unsigned char before[sizeof(Board)];
    std::memcpy(before,&parent,sizeof(Board));
    for (auto &p : out.state.pieces) {
        p = {};
        p.id = 1;
        p.moved = p.stunned = p.reset_pending = p.initial_pending = true;
        p.hp = p.stun_timer = 255;
    }
#endif
    // Pieces must be last. All other state (including queue, cargo, marks
    // and rights) survives. add() and release() overwrite the whole slot.
    std::memcpy(&out.state,&parent,offsetof(Board,pieces) + parent.count*sizeof(Piece));
    try {
        Resolver{out.state,ids,nullptr}.apply(Command{route});
        out.status = out.state.choice.kind == Prompt::none ? Status::completed : Status::pending;
    } catch (const Unsupported &) {
        out.status = Status::unsupported;
    }
#if defined(DUPRE_CHECK_GENERATED)
    if (std::memcmp(before,&parent,sizeof(Board)))
        throw std::logic_error("modified search parent");
    const Step full = resolve(parent,Command{route},ids);
    check_generated_step(full,out);
#endif
}
