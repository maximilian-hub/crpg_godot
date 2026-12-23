// Diagnostic library only. Link in place of search_wire.cpp to observe the
// board copied on the background thread. Never supply a playable move.
#include "search_json.hpp"
#include "search_wire.hpp"

namespace dupre::wire {
std::string think(const std::string &bytes, bool, Clock::time_point, const std::atomic<bool> *,
                  std::atomic<bool> *) noexcept try {
    auto input = parse(bytes);
    auto snapshot = decode(field(input.get(), "position"), false);
    reserve_ids(snapshot, 8*(max_depth+1));
    auto copy = snapshot;
    copy.include_order = true;
    Actions moves;
    generate(copy.board, moves);
    Document result(record({{"status",text("unsupported")}, {"state",encode(copy,true).release()},
                            {"legal",descriptors(copy,moves).release()}}), cJSON_Delete);
    return print(result);
} catch (...) {
    return R"({"status":"unsupported"})";
}
} // namespace dupre::wire
