#include "strategy.hpp"
#include "search_json.hpp"
#include <iostream>
#include <iterator>

namespace {
using namespace dupre;
using namespace dupre::wire;

int count(const cJSON *item, const char *key) {
    auto value = field(item,key);
    if (!cJSON_IsNumber(value) || value->valuedouble != value->valueint || value->valueint < 0)
        throw std::invalid_argument(key);
    return value->valueint;
}

bool flag(const cJSON *item, const char *key, bool fallback) {
    auto v = cJSON_GetObjectItemCaseSensitive(item,key);
    if (!v) return fallback;
    if (!cJSON_IsBool(v)) throw std::invalid_argument(key);
    return cJSON_IsTrue(v);
}

struct Step { int depth, limit; };

std::vector<Step> schedule(const cJSON *q) {
    const int d = count(q,"depth"), cap = count(q,"limit");
    auto steps = cJSON_GetObjectItemCaseSensitive(q,"steps");
    if (!steps) return {{d,cap}};
    if (!cJSON_IsArray(steps) || cap>10000000 || d>forcing::maximum)
        throw std::invalid_argument("invalid schedule");
    int total = 0, prior = 0;
    std::vector<Step> plan;
    const cJSON *v;
    cJSON_ArrayForEach(v, steps) {
        Step s{count(v,"depth"),count(v,"limit")};
        if (s.depth<=prior || s.depth>d || s.limit>cap-total || !s.limit)
            throw std::invalid_argument("invalid step");
        total += s.limit;
        prior = s.depth;
        plan.push_back(s);
    }
    if (!prior || prior!=d || total!=cap) throw std::invalid_argument("incomplete schedule");
    return plan;
}

Document run(const cJSON *q) {
    auto s = decode(field(q,"position"),false);
    auto side = field(q,"side");
    if (!cJSON_IsTrue(field(q,"win")) || !cJSON_IsString(side) ||
        std::string(side->valuestring)!=(s.board.actor==Side::white?"white":"black") ||
        cJSON_GetObjectItemCaseSensitive(q,"first") || cJSON_GetObjectItemCaseSensitive(q,"guide"))
        throw std::invalid_argument("Only an unaided attack by the mover is supported");
    const auto ids = reserve_ids(s,96);
    const auto plan = schedule(q);
    forcing::Limits limits{};
    limits.reuse = flag(q,"reuse",true);
    limits.wide = flag(q,"wide",false);
    std::atomic<bool> cancelled{false};
    if (flag(q,"cancel",false)) {
        cancelled = true;
        limits.cancel = &cancelled;
    }
    const int allowance = cJSON_GetObjectItemCaseSensitive(q,"usec") ? count(q,"usec") : -1;
    std::vector<forcing::Result> trials;
    int work = 0;
    trials.reserve(plan.size());
    const auto start = forcing::Clock::now();
    if (allowance>=0) limits.deadline = start+std::chrono::microseconds(allowance);
    for (auto step : plan) {
        limits.depth = step.depth;
        limits.work = step.limit;
        trials.push_back(forcing::prove(s.board,ids,limits));
        const auto &a = trials.back();
        work += a.work;
        if ((a.verdict!=forcing::Verdict::limit && a.verdict!=forcing::Verdict::unknown) ||
            (!a.work && step.depth>1)) break;
    }
    const auto end = forcing::Clock::now();
    auto &answer = trials.back();
    if (end >= limits.deadline) {
        answer.verdict = forcing::Verdict::interrupted;
        answer.tokens.clear();
    }
    constexpr const char *status[]{"candidate","unknown","limit","interrupted","unsupported"};
    auto sequence = list(), attempts = list();
    for (int step : answer.tokens) add(sequence,number(step));
    for (std::size_t i=0;i<trials.size();++i) {
        const auto &a = trials[i];
        add(attempts,record({{"status",text(status[int(a.verdict)])},{"depth",number(plan[i].depth)},
              {"work",number(a.work)},{"prompts",number(a.prompts)},{"nodes",number(a.nodes)},
              {"hits",number(a.hits)},{"deepest",number(a.deepest)},{"examined",number(a.examined)},
              {"excluded",number(a.excluded)}}));
    }
    return Document(record({{"status",text(status[int(answer.verdict)])},{"tokens",sequence},
            {"work",number(work)},{"attempts",attempts},
            {"us",number(std::chrono::duration_cast<std::chrono::microseconds>(end-start).count())}}),
            cJSON_Delete);
}
}

int main() try {
    auto tests = parse(std::string(std::istreambuf_iterator<char>(std::cin),{}));
    if (!cJSON_IsArray(tests.get())) throw std::invalid_argument("Expected questions");
    const cJSON *q;
    std::cout << '[';
    int n = 0;
    cJSON_ArrayForEach(q, tests.get()) {
        if (n++) std::cout << ',';
        std::cout << print(run(q));
    }
    std::cout << "]\n";
} catch (const std::exception &error) {
    std::cerr << error.what() << '\n';
    return 1;
}
