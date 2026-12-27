    const Piece *enemy[2]{};
    int points[2]{};
    for (int i=0;i<b.count;++i) {
        const Piece &p=b.pieces[i];
        const int side=static_cast<int>(p.side);
        if (king(p.type)) {
            // Preserve the general scorer on authored positions with
            // multiple kings of one side.
            if (enemy[1-side]) return general_score(b,perspective,ply);
            enemy[1-side]=&p;
            points[side]+=5*p.hp;
        } else points[side]+=material(p.type);
    }
    if (!enemy[0] || !enemy[1]) return general_score(b,perspective,ply);
    bool hit[2]{};
    for (int i=0;i<b.count;++i) {
        const auto &p=b.pieces[i];
        const int side=static_cast<int>(p.side);
        if (!hit[side] && attacks(b,p,enemy[side]->at)) hit[side]=true;
    }
    const int value=10*(points[0]-points[1]+int(hit[0])-int(hit[1]));
    return total+(perspective==Side::white ? value : -value);
