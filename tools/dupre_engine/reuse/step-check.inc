#if defined(DUPRE_CHECK_GENERATED)
// Debug-only differential check. Compare every active field. Inactive slots
// are deliberately different. Padding has no semantics.
static void check_generated_step(const Step &full, const Step &fast) {
    auto equal = [](bool same) {
        if (!same) throw std::logic_error("generated step mismatch");
    };
    equal(full.status == fast.status);
    if (fast.status == Status::unsupported) return;
    const Board &a = full.state, &b = fast.state;
    equal(a.cells == b.cells && a.count == b.count && a.actor == b.actor &&
          a.result == b.result && a.defeated == b.defeated && a.defeats == b.defeats &&
          a.passes == b.passes && a.cooldowns_disabled == b.cooldowns_disabled &&
          a.turn == b.turn && a.next_id == b.next_id && a.sequence == b.sequence &&
          memo::strict(a.last,b.last) && a.streams == b.streams);
    for (int i=0; i<a.count; ++i) equal(memo::same(a.pieces[i],b.pieces[i]));
    for (int i=0; i<2; ++i) {
        equal(a.stored[i].turns == b.stored[i].turns);
        equal(memo::same(a.stored[i].piece,b.stored[i].piece));
    }
    equal(a.mortar_count == b.mortar_count && a.queued == b.queued);
    for (int i=0; i<a.mortar_count; ++i) {
        const auto &x = a.mortars[i], &y = b.mortars[i];
        equal(x.id == y.id && x.owner == y.owner && x.landing == y.landing && x.anchor == y.anchor);
    }
    const auto &p = a.pursuit, &q = b.pursuit;
    equal(p.sources == q.sources && p.count == q.count && p.marks == q.marks && p.black_marks == q.black_marks);
    for (int i=0; i<p.count; ++i) {
        const auto &x = p.shots[i], &y = q.shots[i];
        equal(x.id == y.id && x.owner == y.owner && x.target == y.target &&
              x.due == y.due && x.at == y.at && x.mortars_before == y.mortars_before);
    }
    for (int i=0; i<a.queued; ++i) {
        const auto &x = a.queue[i], &y = b.queue[i];
        equal(x.sequence == y.sequence && x.caller == y.caller && x.event == y.event &&
              x.priority == y.priority);
    }
    const auto &x = a.choice, &y = b.choice;
    equal(x.kind == y.kind && x.caller == y.caller && x.primary == y.primary &&
          x.recipient == y.recipient && x.owner == y.owner && x.actor == y.actor &&
          x.sequence == y.sequence && x.phase == y.phase && x.promoted == y.promoted &&
          x.event == y.event && x.remaining == y.remaining && x.previous == y.previous &&
          x.released == y.released && x.targets == y.targets && x.count == y.count);
}
#endif
