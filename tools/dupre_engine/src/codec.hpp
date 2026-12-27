#pragma once

#include "resolve.hpp"
#include <cjson/cJSON.h>
#include <memory>
#include <string>

namespace dupre::wire {
// Only the offline transport uses cJSON. All names are owned by the
// request. Index zero encodes an absent history ID.
struct Snapshot {
    Board board;
    bool include_order = false; // optional diagnostic field, never a play input
    std::vector<std::string> names{""};
    Id lookup(const std::string &name) const;
    Id intern(const std::string &name);
};

using Document = std::unique_ptr<cJSON, decltype(&cJSON_Delete)>;
Snapshot decode(const cJSON *input, bool detailed);
bool accepts(const Snapshot &snapshot, const cJSON *descriptor);
Document encode(const Snapshot &snapshot, bool detailed);
Command command(const Snapshot &snapshot, const cJSON *record);
Document trace(const Snapshot &snapshot, const Events &events);
IdSupply reserve_ids(Snapshot &snapshot, Id pairs);
Document descriptors(const Snapshot &snapshot, const Actions &actions);
} // namespace dupre::wire
