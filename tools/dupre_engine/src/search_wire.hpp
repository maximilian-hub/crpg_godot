#pragma once

#include "search.hpp"
#include <string>

namespace dupre::wire {
// One public position with depth, work and clock limits per call.
std::string think(const std::string &bytes, bool tables, Clock::time_point submitted,
                  const std::atomic<bool> *cancel, std::atomic<bool> *searched,
                  bool offline_wraith = false, bool retained_wins = false) noexcept;
}
