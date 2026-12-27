    // Keep the original stationary shield or immediate tactical answer
    // when possible. Only compare escapes if those options all fail.
    const bool flight = immediate && king_piece.hp == 1 && !king_piece.stunned && n &&
                        !b.queued && !b.mortar_count && !b.pursuit.count &&
                        !b.stored[0].piece.id && !b.stored[1].piece.id;
    auto has_exit = [&]() {
        const Square at = king_piece.at;
        const Byte saved = view.cells[at];
        view.cells[at] = 0;
        bool found = false;
        for (int dy=-1;dy<=1 && !found;++dy) for (int dx=-1;dx<=1;++dx) {
            if ((!dy && !dx) || !inside(row(at)+dy,col(at)+dx)) continue;
            const Square to = square(row(at)+dy,col(at)+dx);
            if (view.at(to)) continue;
            bool safe = true;
            for (int i=0;i<view.count;++i) {
                const Piece &p = view.pieces[i];
                if (p.side != ch.owner && attacks(view,p,to)) { safe = false; break; }
            }
            if (safe) { found = true; break; }
        }
        view.cells[at] = saved;
        return found;
    };
    double flight_score = -1e9;
    Square exit = absent;
    bool wins = false;
