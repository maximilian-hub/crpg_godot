// Reconstruct the full Classic array for independent checks of recorded positions.
#include <lookup.hpp>
#include <cstdio>

int main() {
    using namespace dupre::ending;
    for (Key i = 0; i < count; ++i) {
        if (std::putchar(static_cast<unsigned char>(lookup(i))) == EOF) return 1;
    }
    return std::fflush(stdout) == EOF ? 1 : 0;
}
