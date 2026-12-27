            // Try an attack on the opposing king before a quiet move.
            // This is an ordering hint: no action is removed or scored.
            if (left >= 3) {
                Square victim = absent;
                for (int i=0;i<b.count;++i) {
                    const auto &p = b.pieces[i];
                    if (p.side != b.actor && p.type == Type::classic) victim = p.at;
                }
                ensure(victim != absent);
                std::stable_partition(order.begin(),order.end(),[&](int i) {
                    const auto &m = moves[i];
                    auto projected = *b.at(m.from);
                    if (projected.type == Type::classic) return false;
                    projected.at = m.to;
                    return attacks(b,projected,victim);
                });
            }
