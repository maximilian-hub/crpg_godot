// Diagnostic translation unit only. Every insertion must overwrite old state.
#include "resolve.cpp"
#include <iostream>

namespace dupre {
void require_slot(bool ok) {
    if (!ok) throw std::logic_error("reused piece slot retained data");
}

int slots() {
    const IdSupply ids{0,200,100,0};
    int verified = 0;
    for (Side side : {Side::white,Side::black}) {
        for (int n=2; n<64; ++n) {
            Board start;
            start.actor = side;
            for (int i=0; i<n; ++i) {
                Piece &p = start.pieces[i];
                p.at = static_cast<Square>(i);
                p.id = i+1;
                p.side = i%2 ? Side::white : Side::black;
                p.hp = p.max_hp = p.power = 1;
                if (i<2) p.type = Type::slime;
                start.cells[i] = ++start.count;
            }
            const auto target = static_cast<Square>(n);
            const Id carrier = side==Side::white ? 2 : 1;
            for (bool release : {false,true}) {
                Step plain{start}, poisoned{start};
                for (auto *state : {&plain.state,&poisoned.state}) {
                    if (state == &poisoned.state) {
                        auto &p = state->pieces[n];
                        p.id = 101;
                        p.side = side==Side::white ? Side::black : Side::white;
                        p.hp = p.max_hp = p.stun_timer = p.power = 255;
                        p.moved = p.stunned = p.reset_pending = p.initial_pending = true;
                        p.grants = grant_options;
                        p.grant_count = 4;
                        p.cooldown = p.scheduled = 99;
                    }
                    Resolver resolver{*state,ids,nullptr};
                    if (release) {
                        auto &p = state->cargo(side).piece;
                        p.id = 109;
                        p.side = side;
                        p.type = Type::knight;
                        p.hp = p.max_hp = p.power = 1;
                        p.grants[0] = Type::rook;
                        p.grant_count = 1;
                        resolver.release(carrier,target);
                    } else resolver.add(Type::bone,side,target);
                    require_slot(state->at(target)==&state->pieces[n] && state->count==n+1);
                    require_slot(state->at(target)->id == (release ? 109 : 200));
                    require_slot(state->next_id == (release ? 0u : 1u));
                    require_slot(!state->cargo(side).piece.id);
                }
                check_generated_step(plain,poisoned);
                ++verified;
            }
        }
    }
    return verified;
}
} // namespace dupre

int main() {
    std::cout << dupre::slots() << " " << sizeof(dupre::Board)
              << " " << sizeof(dupre::Piece) << '\n';
}
