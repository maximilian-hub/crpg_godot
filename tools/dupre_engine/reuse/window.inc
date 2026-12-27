            // Use last iteration's value as a hypothesis solely on the
            // first route. An edge is a bound. Reopen before publishing.
            const bool narrow = !ply && left >= 5 && !limits.exact_roots && !best.count &&
                                out.selected.count && r.action == out.selected.moves[0].action &&
                                std::abs(out.selected.score) < victory-max_depth-1;
            if (narrow) {
                ++out.scouts;
                probe.lo = out.selected.score-11;
                probe.hi = out.selected.score+11;
            }
