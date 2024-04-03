from dataclasses import dataclass
from math import isfinite


@dataclass
class Detector:
    center: float
    slack: float
    limit: float
    up: float = 0.0
    down: float = 0.0

    def __post_init__(self):
        if (
            not all(
                isfinite(x)
                for x in (self.center, self.slack, self.limit, self.up, self.down)
            )
            or self.slack < 0
            or self.limit <= 0
            or not 0 <= self.up < self.limit
            or not 0 <= self.down < self.limit
        ):
            raise ValueError("invalid detector parameters or accumulators")

    def update(self, value):
        delta = value - self.center
        if not isfinite(delta):
            raise ValueError("invalid reading")
        up = max(0.0, self.up + delta - self.slack)
        down = max(0.0, self.down - delta - self.slack)
        if not isfinite(up + down):
            raise ValueError("accumulator overflow")
        if max(up, down) >= self.limit:
            self.up = self.down = 0.0
            return "high" if up >= self.limit else "low"
        self.up, self.down = up, down
        return None


def alarms(values, *, center, slack, limit):
    detector = Detector(center, slack, limit)
    for index, v in enumerate(values):
        signal = detector.update(v)
        if signal:
            yield index, signal
