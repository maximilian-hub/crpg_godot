    // A solved primary consumes the same work as the checked resolver.
    // Do not publish an interrupted probe, credit a search iteration or
    // tell the game to end. Respond to each new position independently.
    bool solved_ending() {
        if (root.count > 3 || limits.opening || limits.exact_roots ||
            (limits.work >= 0 && limits.work < int(legal.size()) + 4)) return false;
        const int root_distance = ending::lookup(ending::index(root));
        if (root_distance == ending::invalid) return false;
        std::vector<Row> routes;
        routes.reserve(legal.size()+3);
        Line best{};
        best.score = -infinity;
        const auto consider = [&](Plan plan, const Step &s) {
            if (s.status != Status::completed) throw Stop::unsupported;
            const Board &child = s.state;
            int distance;
            if (child.result == Result::ongoing) {
                if (child.actor == root.actor) throw Stop::unsupported;
                const int reply = ending::lookup(ending::index(child));
                if (reply == ending::invalid) throw Stop::unsupported;
                distance = reply > 0 ? -1-reply : reply < 0 ? 1-reply : 0;
            } else {
                if (!won(child.result,root.actor)) throw Stop::unsupported;
                distance = 1;
            }
            const int score = ending::distance_score(distance);
            if (score > best.score) best = Line{score,{plan},1};
            ++out.counts.leaves;
            routes.push_back({plan,score,Bound::exact});
        };
        for (Action a : legal) {
            const Step first = apply(root,Command{a});
            if (first.status == Status::pending) {
                if (first.state.choice.kind != Prompt::promotion || first.state.choice.owner != root.actor)
                    throw Stop::unsupported;
                ++out.prompts;
                for (Type option : promotions)
                    consider(Plan{a,option},apply(first.state,Command{{},Prompt::promotion,option}));
            } else consider(Plan{a,{}},first);
        }
        poll();
        if (!best.count || best.score != ending::distance_score(root_distance)) throw Stop::unsupported;
        out.solution = std::move(routes);
        out.distance = root_distance;
        out.selected = best;
        out.scored = true;
        out.verification = Verification::tablebase;
        return true;
    }
