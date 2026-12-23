// Standalone worker lifetime checks, with the same request format as Godot.
#include "worker.hpp"
#include "search_wire.hpp"
#include <cassert>
#include <iostream>
#include <thread>

using dupre::worker::command;
using dupre::Clock;
using namespace std::chrono_literals;

namespace {
std::string wait(const std::string &token) {
    const auto limit = Clock::now()+3s;
    while (Clock::now()<limit) {
        auto status = command("take "+token);
        if (status!="pending" && status!="searching") return status;
        std::this_thread::sleep_for(100us);
    }
    return "timeout";
}

void reach(const std::string &token, const std::string &status) {
    const auto limit = Clock::now()+3s;
    while (command("state "+token)!=status) {
        assert(Clock::now()<limit);
        std::this_thread::sleep_for(100us);
    }
}
} // namespace

int main() {
    std::string slow, fast;
    std::getline(std::cin,slow);
    std::getline(std::cin,fast);
    assert(!slow.empty() && !fast.empty());
    std::atomic<bool> cancel{false}, searched{false};
    // Simulate eight seconds before pickup. No new clock on dequeue.
    auto expired = dupre::wire::think(slow,false,Clock::now()-8s,&cancel,&searched);
    assert(!searched && expired.find(R"("stop":"clock")")!=std::string::npos);
    assert(command("idle")=="idle");
    assert(wait(command("start {"))==R"({"status":"unsupported"})");
    for (int i=0;i<100;++i) {
        const auto old = command("start "+slow);
        if (i%2) reach(old,"searching");
        assert(command("start "+fast)=="busy");
        assert(command("cancel "+old)=="cancelled");
        const auto next = command("start "+fast);
        assert(next!=old && command("cancel "+old)=="stale" && command("take "+old)=="stale");
        reach(next,"ready");
        if (i%3==0) {
            assert(command("cancel "+next)=="cancelled");
        } else {
            assert(wait(next).find(R"("verification":"won")")!=std::string::npos);
        }
        assert(command("take "+next)=="stale" && command("idle")=="idle");
    }
    reach(command("start "+slow),"searching");
    dupre::worker::shutdown();
    assert(command("start "+fast)=="closed");
    dupre::worker::shutdown();
    std::cout << "100 replacements, shutdown, deadline and invalid input passed\n";
}
