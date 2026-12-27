    // Finishing by N and holding through N-1 are different claims. A
    // successful pair fixes the longest possible resistance, including
    // the submitted move. Any uncovered branch resumes ordinary search.
    bool verify_defense(const Line &line, int depth) {
        if (depth >= limits.depth || limits.exact_roots || out.defense_work ||
            line.count < 2 || line.count > 6 || line.count > depth+int(limits.witness) ||
            line.score != line.count-victory || line.moves[0].grant || line.moves[0].promotion)
            return false;
        const auto &table = out.tables.back();
        if (std::none_of(table.begin(),table.end(),[&](const Row &r) {
            return r.bound == Bound::exact && r.plan == line.moves[0] && r.score == line.score;
        })) return false;
        const Total ordinary = out.counts.resolutions-out.strategy_work;
        const Total fuel = std::clamp<Total>(ordinary/4,64,65536);
        Strategy force{*this,line,fuel,Goal::defeat};
        if (!force.covers(root,0,0)) return false;
        Strategy delay{*this,line,fuel,Goal::delay};
        if (!delay.covers(root,0,0)) return false;
        poll();
        out.force = std::move(force.tokens);
        out.delay = std::move(delay.tokens);
        out.verification = Verification::longest_defense;
        return true;
    }
