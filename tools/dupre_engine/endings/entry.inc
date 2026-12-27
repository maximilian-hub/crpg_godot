        // An endpoint can be solved after a capture or promotion. Keep
        // one explicit reply when available for root vetoes. The entry
        // itself costs the ordinary resolution and no fictitious depth.
        if (root.count == 4 && b.count <= 3 && (ply >= 2 || !left) &&
            b.result == Result::ongoing) {
            const int d = ending::lookup(ending::index(b));
            if (d != ending::invalid) {
                const int from_root = b.actor == root.actor ? d : -d;
                const int total = from_root > 0 ? from_root+ply :
                                  from_root < 0 ? from_root-ply : 0;
                Line value{ending::distance_score(total)};
                value.ending = static_cast<std::int16_t>(d);
                poll();
                if (witness) ++out.counts.nodes;
                ++out.counts.leaves;
                ++out.entries;
                return value;
            }
        }
