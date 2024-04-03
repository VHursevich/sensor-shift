from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import median
import csv, math, json, tempfile, os
from collections import defaultdict
from cusum import Detector


def observations(stream):
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != ["second", "channel", "reading"]:
        raise ValueError("expected second,channel,reading")
    for second, channel, value in rows:
        tick = int(second)
        x = float(value)
        if tick < 0 or not channel.strip() or not math.isfinite(x):
            raise ValueError(f"invalid row {rows.line_num}")
        yield tick, channel, x


@dataclass
class Channel:
    detector: Detector
    last: int | None = None
    seen: int = 0


class Monitor:
    def __init__(self, channels, max_gap):
        if not channels or type(max_gap) is not int or max_gap < 1:
            raise ValueError("invalid channel set or maximum gap")
        self.channels = channels
        self.max_gap = max_gap

    def feed(self, tick, name, value):
        if name not in self.channels:
            raise ValueError(f"unconfigured channel {name}")
        state = self.channels[name]
        d = state.detector
        if type(tick) is not int or tick < 0 or not math.isfinite(value):
            raise ValueError("invalid observation")
        events = []
        if state.last is not None:
            elapsed = tick - state.last
            if elapsed <= 0:
                raise ValueError(f"time did not advance for {name}")
            if elapsed > self.max_gap:
                events.append(
                    dict(second=tick, channel=name, kind="gap", elapsed=elapsed)
                )
                d.up = d.down = 0.0
        direction = d.update(value)
        state.last = tick
        state.seen += 1
        if direction:
            events.append(
                dict(
                    second=tick,
                    channel=name,
                    kind=direction,
                    reading=value,
                    center=d.center,
                    sample=state.seen,
                )
            )
        return events

    def write(self, path):
        path = Path(path)
        payload = dict(
            version=1,
            max_gap=self.max_gap,
            channels={k: asdict(s) for k, s in sorted(self.channels.items())},
        )
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
            try:
                json.dump(payload, f, indent=2, allow_nan=False)
                f.write("\n")
                f.close()
                os.replace(tmp, path)
            finally:
                tmp.unlink(missing_ok=True)

    @classmethod
    def read(cls, path):
        doc = json.loads(Path(path).read_text())
        try:
            if doc["version"] != 1 or not isinstance(doc["channels"], dict):
                raise ValueError("unsupported schema")
            channels = {}
            for name, row in doc["channels"].items():
                last, n = row["last"], row["seen"]
                if (
                    not name.strip()
                    or type(n) is not int
                    or n < 0
                    or (n == 0) != (last is None)
                    or last is not None
                    and (type(last) is not int or last < 0)
                ):
                    raise ValueError("invalid checkpoint counter")
                channels[name] = Channel(Detector(**row["detector"]), last, n)
            return cls(channels, doc["max_gap"])
        except (TypeError, KeyError) as e:
            raise ValueError("malformed checkpoint") from e


def calibrate(records, max_gap=5, floor=0.01, slack=0.5, limit=5):
    if not math.isfinite(floor) or floor <= 0:
        raise ValueError("positive scale floor required")
    samples = defaultdict(list)
    last = {}
    for tick, name, x in records:
        if tick <= last.get(name, -1):
            raise ValueError("calibration time must increase per channel")
        samples[name].append(x)
        last[name] = tick
    channels = {}
    for name, xs in samples.items():
        if len(xs) < 5:
            raise ValueError(f"need five quiet observations for {name}")
        center = median(xs)
        scale = max(floor, 1.4826 * median(abs(v - center) for v in xs))
        channels[name] = Channel(Detector(center, slack * scale, limit * scale))
    return Monitor(channels, max_gap)
