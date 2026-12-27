    static int center_distance(Square sq) {
        const int r=row(sq), c=col(sq);
        return std::max(std::max(3-r,r-4),std::max(3-c,c-4));
    }

    // In this small family each action can change only the mover's king
    // square. Within an equal score, prefer the closer king. This changes
    // no static score and removes no move from consideration.
    void prefer_center(std::vector<Ranked> &ordered) const {
        const Board &b=root;
        if (b.count!=4 || limits.opening || b.result!=Result::ongoing ||
            b.defeats || b.passes || b.queued || b.choice.kind!=Prompt::none ||
            b.mortar_count || b.pursuit.count || b.stored[0].piece.id || b.stored[1].piece.id) return;
        int kings[2]{},extras[2]{};
        const Piece *own=nullptr;
        for (int i=0;i<4;++i) {
            const Piece &p=b.pieces[i];
            if (p.grant_count || p.stun_timer || p.stunned || p.scheduled || p.reset_pending ||
                p.initial_pending || p.cooldown || p.hp!=1 || p.max_hp!=1 || p.power!=1) return;
            const int c=static_cast<int>(p.side);
            switch (p.type) {
            case Type::classic:
                if (p.side==b.actor) own=&p;
                ++kings[c];
                break;
            case Type::pawn: case Type::knight: case Type::bishop: case Type::rook: case Type::queen:
                ++extras[c];
                break;
            default: return;
            }
        }
        if (!own || kings[0]!=1 || kings[1]!=1 || extras[0]!=1 || extras[1]!=1) return;
        const auto distance=[&](const Ranked &r) {
            return center_distance(r.action.id==own->id ? r.action.to : own->at);
        };
        std::stable_sort(ordered.begin(),ordered.end(),[&](const Ranked &a,const Ranked &b) {
            return distance(a)<distance(b);
        });
    }
