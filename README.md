# When did the sensor drift?

A reading can sit inside the usual range for minutes while its average slowly moves. This two-sided cumulative sum keeps a running balance of small deviations in both directions.

```python
from cusum import alarms
values = [10, 10.1, 9.9, 11, 11, 11, 11]
print(list(alarms(values, center=10, slack=.25, limit=3)))
# [(6, 'high')]
```

Indices start at zero. An alarm resets both accumulators. Set slack and limit in the original measurement units, and calibrate them on quiet periods. The detector assumes a fixed reference level.

`python3 -m unittest` checks the reset behavior and a quiet trace.
