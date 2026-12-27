#pragma once

#include "codec.hpp"
#include <stdexcept>

namespace dupre::wire {
using Node = cJSON *;
inline const cJSON *field(const cJSON *o, const char *key) {
    auto v = cJSON_GetObjectItemCaseSensitive(o,key);
    if (!v) throw std::invalid_argument(key);
    return v;
}

inline Node number(std::int64_t n) { return cJSON_CreateNumber(n); }
inline Node text(const char *s) { return cJSON_CreateString(s); }
inline Node list() { return cJSON_CreateArray(); }
inline void add(Node dst, Node child) { cJSON_AddItemToArray(dst,child); }
inline Node record(std::initializer_list<std::pair<const char *,Node>> fields = {}) {
    auto dst = cJSON_CreateObject();
    for (const auto &item : fields) cJSON_AddItemToObject(dst,item.first,item.second);
    return dst;
}

inline Node move(const Snapshot &s, Action action) {
    auto one = descriptors(s,{action});
    auto result = cJSON_DetachItemFromArray(one.get(),0);
    cJSON_DeleteItemFromObjectCaseSensitive(result,"color");
    return result;
}

inline Document parse(const std::string &bytes) {
    if (bytes.find('\0') != std::string::npos || bytes.find("\\u0000") != std::string::npos)
        throw std::invalid_argument("embedded zero");
    Document input(cJSON_ParseWithOpts(bytes.c_str(),nullptr,true),cJSON_Delete);
    if (!input) throw std::invalid_argument("invalid json");
    return input;
}

inline std::string print(const Document &doc) {
    std::unique_ptr<char,decltype(&cJSON_free)> json(cJSON_PrintUnformatted(doc.get()),cJSON_free);
    if (!json) throw std::runtime_error("serialization failed");
    return json.get();
}
} // namespace dupre::wire
