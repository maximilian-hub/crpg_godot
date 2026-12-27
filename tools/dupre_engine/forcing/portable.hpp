// Inside dupre::continuation. The referee and solver speak in the local
// order returned by generate(). A future move runs against a fresh export.
// Keep every non-grant slot. Number only the grants in target square order
// on the wire, including entire defense subtrees (of unequal lengths).
struct GrantOrder {
    std::vector<int> local, wire;
    explicit GrantOrder(const Board &b,const Actions &actions) {
        std::vector<int> slots;
        for (int i=0;i<int(actions.size());++i) {
            const auto &a=actions[i];
            if (a.kind==Kind::ability && b.at(a.from)->type==Type::quarterly)
                slots.push_back(i);
        }
        const auto less=[&](int i,int j) { return actions[i].to<actions[j].to; };
        if (std::is_sorted(slots.begin(),slots.end(),less)) return;
        auto targets=slots;
        std::sort(targets.begin(),targets.end(),less);
        for (int i=0;i<int(actions.size());++i) local.push_back(i);
        wire=local;
        for (std::size_t i=0;i<slots.size();++i) {
            local[slots[i]]=targets[i];
            wire[targets[i]]=slots[i];
        }
    }

    int translate(int i,bool receiving) const {
        return local.empty() ? i : (receiving ? local[i] : wire[i]);
    }
};

struct Check {
    Cost &cost;
    const Board &root;
    const IdSupply &ids;
    Plan &plan;
    std::size_t cursor{};

    bool visit(const Board &b, int ply, int commands, bool inside=false, const Action *previous=nullptr) {
        const auto &c=b.choice;
        bool turn=c.kind==Prompt::none;
        if (b.streams!=root.streams) return false;
        if (turn && b.result!=Result::ongoing) {
            plan.latest=std::max(plan.latest,ply);
            return won(b.result,root.actor);
        }
        if ((turn && ply>=plan.bound) || commands>=128 || cursor>=plan.route.size()) return false;
        const bool choose=(turn ? b.actor : c.owner)==root.actor;
        const bool save=choose && turn && ply && !inside;
        const auto begin=cursor;
        // Read either the original local proof or an untrusted portable
        // message. Record its other representation as we verify each node.
        const auto &source=plan.saved ? plan.portable : plan.route;
        auto &target=plan.saved ? plan.route : plan.portable;
        const int token=source[cursor++];
        Actions actions;
        if (turn) generate(b,actions);
        const int n=turn ? int(actions.size()) : forcing::detail::options(c);
        if (n<=0 || (choose ? token<1 || token>n : token!=-n)) return false;
        GrantOrder order(b,actions);
        std::vector<std::pair<std::size_t,std::size_t>> spans;
        if (choose) target[begin]=order.translate(token-1,plan.saved)+1;
        else if (!order.local.empty()) spans.resize(n);
        for (int j=choose ? token-1 : 0;j<(choose ? token : n);++j) {
            if (cost.audit>=budget) throw Halt{};
            if (!(cost.audit++ % 16)) cost.poll();
            const auto start=cursor;
            const int i=plan.saved ? order.translate(j,true) : j;
            Command cmd{};
            if (turn) {
                cmd.action=actions[i];
                if (!ply) plan.primary=cmd.action;
            } else {
                cmd=forcing::detail::select(c,i);
                if (choose && !plan.choices.accept(b,previous,cmd,commands==1)) return false;
            }
            const auto child=resolve(b,cmd,ids);
            if ((child.status!=Status::completed && child.status!=Status::pending) ||
                !visit(child.state,ply+int(turn),commands+1,inside || save,turn ? &cmd.action : nullptr)) return false;
            if (!spans.empty()) spans[order.translate(j,plan.saved)]={start,cursor};
        }
        if (!spans.empty()) {
            std::vector<int> sorted;
            sorted.reserve(cursor-begin-1);
            for (auto [a,z]:spans) sorted.insert(sorted.end(),target.begin()+a,target.begin()+z);
            std::copy(sorted.begin(),sorted.end(),target.begin()+begin+1);
        }
        if (save) {
            if (plan.replies.size()>=packets::branches) return false;
            // A parent's defense permutation may still move this slice.
            const auto at=plan.outgoing.size();
            plan.outgoing.insert(plan.outgoing.end(),plan.portable.begin()+begin,plan.portable.begin()+cursor);
            plan.replies.push_back({diagram(b),ply,at,plan.outgoing.size()});
        }
        return true;
    }
};
