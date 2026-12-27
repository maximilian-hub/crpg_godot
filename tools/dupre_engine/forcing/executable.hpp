#pragma once

// The normal player already knows how to execute certain choices. Only
// allow a certificate to use one of those answers in exactly that context.
#include "judgment.hpp"
#include "search_json.hpp"
#include <optional>

namespace dupre::executable {

inline bool placement(Prompt k) {
    return k==Prompt::split || k==Prompt::raise_dead;
}

struct Root {
    std::optional<Type> promotion{};
    int placed{}, promoted{};

    bool accept(const Board &b, const Action *previous, const Command &answer, bool initial) {
        const auto &c=b.choice;
        if (c.kind!=answer.answer) return false;
        if (placement(c.kind)) {
            if (policy(b).target!=answer.target) return false;
            ++placed;
            return true;
        }
        if (!previous || c.kind!=Prompt::promotion || c.released ||
            c.caller!=previous->id || c.actor!=previous->side || c.owner!=previous->side ||
            previous->kind!=Kind::move) return false;
        const auto *p=b.find(c.caller);
        if (!p || p->type!=Type::pawn || p->side!=c.owner || p->at!=previous->to) return false;
        if (initial) promotion=answer.selection;
        ++promoted;
        return true;
    }

    wire::Node play(const wire::Snapshot &s, Action action) const {
        auto item=wire::move(s,action);
        if (promotion) {
            const char *names[]={"queen","rook","bishop","knight"};
            for (int i=0;i<4;++i)
                if (*promotion==promotions[i]) cJSON_AddStringToObject(item,"promotion",names[i]);
        }
        return item;
    }
};
}
