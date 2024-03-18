from math import isfinite


def alarms(values, *, center, slack, limit):
    if not all(map(isfinite, (center, slack, limit))) or slack < 0 or limit <= 0:
        raise ValueError("invalid detector parameters")
    up = down = 0.0
    for index, v in enumerate(values):
        if not isfinite(v):
            raise ValueError(f"missing reading at {index}")
        delta = v - center
        up = max(0.0, up + delta - slack)
        down = max(0.0, down - delta - slack)
        if max(up, down) >= limit:
            yield index, "high" if up >= limit else "low"
            up = down = 0.0
