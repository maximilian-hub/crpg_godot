#pragma once

#include <string>

namespace dupre::worker {
// Godot calls these on the main thread. All arguments and replies are owned.
std::string command(const std::string &message) noexcept;
void shutdown();
}
