    // Separate from the score table. An address match merely suggests
    // one route to look up in the freshly generated legal moves.
    struct Hint {
        std::uint64_t tag = 0;
        Action move{};
        int iteration = 0;
    };
    struct Advice {
        static constexpr std::size_t capacity = 4096;
        std::array<std::vector<Hint>,2> slots;
        const Action *probe(std::uint64_t tag,int iteration) const {
            const auto &old = slots[(iteration-1)&1];
            if (old.empty()) return nullptr;
            const auto &h = old[tag % capacity];
            return h.tag == tag && h.iteration == iteration-1 ? &h.move : nullptr;
        }
        void store(std::uint64_t tag,int iteration,Action move) {
            auto &now = slots[iteration&1];
            if (now.empty()) now.resize(capacity);
            now[tag % capacity] = {tag,move,iteration};
        }
    } advice{};
