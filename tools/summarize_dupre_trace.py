"""Print one JSON summary per TRACE line in the supplied Godot log files."""
import json
import sys
from collections import Counter
from math import ceil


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

    def frame(a, b, parts=None):
        contributions = Counter()
        for x, y, name in segments if parts is None else parts:
            overlap = min(y, b) - max(x, a)
            if overlap > 0:
                contributions[name] += overlap
        active = sum(contributions.values())
        return {"ms": ms(b - a), "ai_ms": ms(active), "outside_ai_ms": ms(b-a-active),
                "compute": {k: ms(v) for k, v in contributions.items()}}

    spans = list(zip(frames, frames[1:]))
    # Exclude padding and partial boundary frames from population statistics.
    # Process-frame intervals include rendering, OS scheduling, waits, etc.;
    # timestamp overlap is not a direct GPU measurement or CPU-time sample.
    during = []
    cursor = 0
    for a, b in spans:
        if not first <= a < b <= done:
            continue
        while cursor < len(segments) and segments[cursor][1] <= a:
            cursor += 1
        end = cursor
        while end < len(segments) and segments[end][0] < b:
            end += 1
        during.append(frame(a, b, segments[cursor:end]))
    during.sort(key=lambda f: f["ms"], reverse=True)
    long_frames = [f for f in during if f["ms"] > 25]
    peaks = Counter()
    for a,b,phase in segments:
        peaks[phase] = max(peaks[phase], b-a)
    def percentile(p):
        return during[len(during)-ceil(p*len(during))]["ms"] if during else None
    worst = max(spans, key=lambda ab: ab[1] - ab[0])
    first_stop = first + slices[0]
    startup = [ab for ab in spans if ab[1] > first and ab[0] < first_stop]
    return dict(row, latency=ms(done - first),
                first_slice=ms(slices[0]) if segments else None,
                first_yield=ms(slices[0]) if len(slices) > 1 else None,
                longest_slice=ms(max(slices)) if segments else None, worst=frame(*worst),
                startup_frame=max((ms(b - a) for a, b in startup), default=0),
                frame_counts=[sum(b - a > t for a, b in spans) for t in (16667, 33333, 50000)],
                frame_count=len(spans), phase_ms={k: ms(v) for k, v in totals.items()},
                during_frames=len(during), p95_ms=percentile(.95), p99_ms=percentile(.99),
                top_frames=during[:3], over_25ms=len(long_frames),
                over_25ms_majority_ai=sum(f["ai_ms"] > f["ms"]/2 for f in long_frames),
                max_phase_segment_ms={k:ms(v) for k,v in peaks.items()})


def ms(usec):
    return round(usec / 1000, 2)


if __name__ == "__main__":
    for path in sys.argv[1:]:
        with open(path) as log:
            for line in log:
                if line.startswith("TRACE "):
                    print(json.dumps(summarize(json.loads(line[6:]))))
