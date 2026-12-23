#pragma once

#include <string>

namespace dupre::wire {
// One public position with depth, work and clock limits per call.
std::string think(const std::string &bytes, bool tables = false) noexcept;
}
