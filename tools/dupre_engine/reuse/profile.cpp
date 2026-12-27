// Sample this single-threaded command-line process only. The game and
// worker builds do not link this translation unit. macOS diagnostic.
#include <array>
#include <atomic>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <dlfcn.h>
#include <mach-o/dyld.h>
#include <sys/time.h>
#include <sys/ucontext.h>

namespace {
using Word = std::uintptr_t;
static_assert(std::atomic<Word>::is_always_lock_free);
static_assert(std::atomic<unsigned>::is_always_lock_free);
constexpr unsigned capacity=500000;
std::array<std::atomic<Word>,capacity> samples{};
std::atomic<unsigned> n{};

void record(int,siginfo_t *,void *context) noexcept {
    const auto &registers=static_cast<ucontext_t *>(context)->uc_mcontext->__ss;
#if defined(__x86_64__)
    const auto pc=registers.__rip;
#elif defined(__aarch64__)
    const auto pc=__darwin_arm_thread_state64_get_pc(registers);
#else
#error Unsupported CPU
#endif
    unsigned k=n.fetch_add(1,std::memory_order_relaxed);
    if (k<capacity) samples[k].store(pc,std::memory_order_relaxed);
}

struct Profile {
    Profile() {
        struct sigaction handler{};
        handler.sa_sigaction=record;
        sigemptyset(&handler.sa_mask);
        handler.sa_flags=SA_SIGINFO|SA_RESTART;
        itimerval every{{0,1000},{0,1000}};
        if (sigaction(SIGPROF,&handler,nullptr) || setitimer(ITIMER_PROF,&every,nullptr)) std::abort();
    }
    ~Profile() {
        itimerval off{};
        if (setitimer(ITIMER_PROF,&off,nullptr) || !n || n>capacity) std::abort();
        const auto *base=_dyld_get_image_header(0);
        const auto slide=_dyld_get_image_vmaddr_slide(0);
        // Resolve only samples within the measured binary to file:line.
        // Record the names of external functions, never address space data.
        for (unsigned i=0;i<n;++i) {
            Dl_info info{};
            const auto pc=samples[i].load(std::memory_order_relaxed);
            if (dladdr(reinterpret_cast<void *>(pc),&info) && info.dli_fbase==base)
                std::fprintf(stderr,"0x%llx\n",static_cast<unsigned long long>(pc-slide));
            else std::fprintf(stderr,"external %s\n",info.dli_sname ? info.dli_sname : "other");
        }
    }
} diagnostic;
}
