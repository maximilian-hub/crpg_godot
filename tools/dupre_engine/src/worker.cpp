#include "worker.hpp"
#include "search_wire.hpp"
#include <condition_variable>
#include <memory>
#include <mutex>
#include <thread>

namespace dupre::worker {
namespace {
struct Job {
    const Clock::time_point submitted;
    const std::string token, payload;
    std::atomic<bool> cancel{false}, searched{false};
    bool claimed = false, ready = false;
    std::string result;

    Job(Clock::time_point start, uint64_t id, std::string input)
        : submitted(start), token(std::to_string(id)), payload(std::move(input)) {}
};

// One board in the preview. A cancelled search can be unwinding when its
// replacement arrives. Only the worker touches cJSON or runs the engine.
class Worker {
    std::mutex mutex;
    std::condition_variable wake;
    std::shared_ptr<Job> current;
    uint64_t sequence = 0;
    bool running = false, stopping = false;
    std::thread thread;

    void loop() {
        std::unique_lock<std::mutex> lock(mutex);
        for (;;) {
            wake.wait(lock, [&] { return stopping || (current && !current->claimed); });
            if (stopping) return;
            const auto job = current;
            running = job->claimed = true;
            lock.unlock();
            auto reply = wire::think(job->payload, false, job->submitted, &job->cancel, &job->searched, true, true);
            lock.lock();
            running = false;
            if (job == current) {
                job->result = std::move(reply);
                job->ready = true;
            }
        }
    }

    void discard() {
        if (current) current->cancel = true;
        current.reset();
    }

public:
    ~Worker() { close(); }

    void close() {
        {
            std::lock_guard<std::mutex> lock(mutex);
            discard();
            stopping = true;
        }
        wake.notify_one();
        if (thread.joinable()) thread.join();
    }

    std::string exchange(const std::string &message) {
        const auto start = Clock::now();
        std::lock_guard<std::mutex> lock(mutex);
        if (stopping) return "closed";
        if (message == "idle") return (!current && !running) ? "idle" : "busy";
        const auto space = message.find(' ');
        if (space == std::string::npos) return "invalid";
        const auto op = message.substr(0,space);
        if (op == "start") {
            if (current) return "busy";
            if (!thread.joinable()) thread = std::thread(&Worker::loop,this);
            auto job = std::make_shared<Job>(start,++sequence,message.substr(space+1));
            auto token = job->token;
            current = std::move(job);
            wake.notify_one();
            return token;
        }
        if (!current || message.substr(space+1) != current->token) return "stale";
        if (op == "cancel") {
            discard();
            return "cancelled";
        }
        if (op != "take" && op != "state") return "invalid";
        if (!current->ready) return current->searched ? "searching" : "pending";
        if (op == "state") return "ready";
        auto reply = std::move(current->result);
        current.reset();
        return reply;
    }
};

Worker &instance() {
    static Worker worker;
    return worker;
}
} // namespace

std::string command(const std::string &message) noexcept try {
    return instance().exchange(message);
} catch (...) {
    return "unavailable";
}

void shutdown() { instance().close(); }
} // namespace dupre::worker
