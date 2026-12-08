"""Summarize rendered turn-boundary traces. Times are milliseconds."""
import bisect
import json
import statistics
import sys


def read_trials(path):
    with open(path) as log:
        for line in log:
            if line.startswith("HANDOFF "):
                yield json.loads(line[8:])


def summarize(trial, color):
    samples = trial["samples"]
    draws = [sample[0] for sample in samples]
    events = trial["events"]
    times = {event: t for t, event in events}
    turn = times["turn_" + color]
    end = next(t for t, label in events if t >= turn and label == "settled")
    start = bisect.bisect_left(draws, turn) - 1
    stop = bisect.bisect_right(draws, end)
    window = samples[start:stop + 1]
    # Include the entire frame containing settlement, including the automatic
    # CPU callback if it begins before the next post-draw notification.
    markers = {label: t for t, label in events if turn <= t <= end}
    def elapsed(first, last):
        return (markers[last] - markers[first]) / 1000 if first in markers and last in markers else None
    slices = [(b - a) / 1000 for (a, name), (b, end_name) in zip(events, events[1:])
              if name == "insights_slice_start" and end_name == "insights_slice_end"
              and turn <= a < times.get("turn_white" if color == "black" else "", float("inf"))]
    idle = [b - a for a, b in zip(draws, draws[1:]) if b <= times["submit_white"]]
    process = trial["process_frames"]
    p = bisect.bisect_left(process, turn)
    valid = all(len(s) == 13 for s in window)
    survivors = [(a, b) for a, b in zip(window, window[1:])
                 if valid and a[4] == b[4] and a[4] != -1]
    return {
        "idle": statistics.median(idle) / 1000,
        "idle_max": max(idle) / 1000,
        "draw_gap": max(b[0] - a[0] for a, b in zip(window, window[1:])) / 1000,
        "process_gap": (process[p] - process[p - 1]) / 1000,
        "turn_to_settled": (end - turn) / 1000,
        "insights_check": elapsed("insights_check", "insights_mate"),
        "insights_mate": elapsed("insights_mate", "insights_scored"),
        "insights_capture": elapsed("insights_snapshot", "insights_captured"),
        "insights_slice_max": max(slices, default=None),
        "sandbox": (markers["controls_done"] - markers["sandbox_settled"]) / 1000,
        "continuous": valid and len({s[1] for s in window}) == 1 and all(
            s[3] > 0 and s[8] and s[9] > 0 and not s[10] and s[11] == 0 and not s[12]
            for s in window),
        "survivors": len(survivors),
        "advanced": sum(b[5] > a[5] and b[6:8] != a[6:8] for a, b in survivors),
    }


if __name__ == "__main__":
    for path in sys.argv[1:]:
        for trial in read_trials(path):
            for color in ("black", "white"):
                print(json.dumps(dict(run=trial["run"], mode=trial["mode"], turn=color,
                                      without_insights=trial["without_insights"],
                                      **summarize(trial, color))))
