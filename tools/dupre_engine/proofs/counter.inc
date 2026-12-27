    // Return the verdict AND a proof for its beneficiary. If the
    // decision owner can obtain their objective, keep only that branch.
    // Otherwise all legal actions must remain in the certificate.
    bool propose(const Board &b, int ply, int commands) {
        const bool primary = b.choice.kind == Prompt::none;
        if (primary && b.result != Result::ongoing) return won(b.result,side);
        if (primary && ply == depth) return false;
        if (commands >= 128 || tokens.size() >= 2000000) throw Exhausted{};
        const Side owner = primary ? b.actor : b.choice.owner;
        const bool attacker = owner == side;
        Actions legal;
        if (primary) generate(b,legal);
        const int count = primary ? int(legal.size()) : options(b.choice);
        if (!count) throw Unresolved{};
        std::vector<int> indices;
        if (primary) {
            indices = order(b,legal,ply);
            require(int(indices.size()) == count,"Incomplete ordering");
        }
        const auto start = tokens.size();
        tokens.push_back(-count);
        struct Span { std::size_t begin, end; };
        std::vector<Span> ranges;
        if (primary) ranges.resize(count);
        for (int k=0;k<count;++k) {
            const int i = primary ? indices[k] : k;
            const auto begin = tokens.size();
            if (work >= limit) throw Exhausted{};
            ++work;
            const auto step = primary ? detail::resolve_generated(b,legal[i],ids) :
                                        resolve(b,answer(b.choice,i),ids);
            if ((step.status != Status::completed && step.status != Status::pending) ||
                step.state.streams != initial.streams) throw Unresolved{};
            const bool victory = propose(step.state,ply+int(primary),commands+1);
            if (victory == attacker) {
                if (primary) previous[ply] = legal[i];
                tokens[start] = i+1;
                tokens.erase(tokens.begin()+start+1,tokens.begin()+begin);
                return victory;
            }
            if (primary) ranges[i] = {begin,tokens.size()};
        }
        // The independent game supplies the legal order. Ranking is
        // solely an exploration hint and never part of a certificate.
        if (primary && !std::is_sorted(indices.begin(),indices.end())) {
            std::vector<int> corrected;
            corrected.reserve(tokens.size()-start-1);
            for (const auto &span : ranges)
                corrected.insert(corrected.end(),tokens.begin()+span.begin,tokens.begin()+span.end);
            require(corrected.size()==tokens.size()-start-1,"Lost branch");
            std::copy(corrected.begin(),corrected.end(),tokens.begin()+start+1);
        }
        return !attacker;
    }
