"""Print one JSON summary per TRACE line in the supplied Godot log files."""
import json
import sys
from collections import Counter


def summarize(row):
    events = row.pop("events")
    frames = row.pop("frames")
    segments = []
    phase = "startup"
    first = start = events[0][0]
    slices = []
    waiting = False
    for (timestamp, event), (end, _) in zip(events, events[1:]):
        if event == "suspend":
            slices.append(timestamp - start)
            waiting = True
        elif event == "resume":
            waiting = False
            start = timestamp
        else:
            phase = event
        if not waiting and phase != "idle":
            segments.append((timestamp, end, phase))
    done = events[-1][0]
    slices.append(done - start)
    totals = Counter()
    for a, b, name in segments:
        totals[name] += b - a

    def frame(a, b):
        contributions = Counter()
        for x, y, name in segments:
            overlap = min(y, b) - max(x, a)
            if overlap > 0:
                contributions[name] += overlap
        return {"ms": ms(b - a), "compute": {k: ms(v) for k, v in contributions.items()}}

    spans = list(zip(frames, frames[1:]))
    worst = max(spans, key=lambda ab: ab[1] - ab[0])
    first_stop = first + slices[0]
    startup = [ab for ab in spans if ab[1] > first and ab[0] < first_stop]
    return dict(row, latency=ms(done - first),
                first_slice=ms(slices[0]) if segments else None,
                first_yield=ms(slices[0]) if len(slices) > 1 else None,
                longest_slice=ms(max(slices)) if segments else None, worst=frame(*worst),
                startup_frame=max((ms(b - a) for a, b in startup), default=0),
                frame_counts=[sum(b - a > t for a, b in spans) for t in (16667, 33333, 50000)],
                frame_count=len(spans), phase_ms={k: ms(v) for k, v in totals.items()})


def ms(usec):
    return round(usec / 1000, 2)


if __name__ == "__main__":
    for path in sys.argv[1:]:
        with open(path) as log:
            for line in log:
                if line.startswith("TRACE "):
                    print(json.dumps(summarize(json.loads(line[6:]))))
