# When did the sensor drift?

A detector keeps a separate balance of small positive and negative deviations on each channel. How much evidence should it need before firing?

~~~sh
python3 -m monitor experiment --trials 500 --shift 1
~~~

| Limit in scale units | Trials with early alarms | Median samples to detection | Missed |
| ---: | ---: | ---: | ---: |
| 3 | 414 | 5 | 0 |
| 5 | 75 | 9 | 0 |
| 8 | 2 | 15 | 0 |

The same seeded Gaussian traces run at each limit. Each trial has 100 quiet readings, then 50 readings shifted up by one standard deviation. An early alarm resets the detector and the trial continues. Delay counts the first changed sample as one. A trial with no correct-direction signal during the final 50 is reported as missed and excluded from the median. Try a shift of -0.3 to see why both numbers matter.

## Resume in the middle of a drift

~~~sh
python3 -m monitor learn initial.json < examples/quiet.csv
python3 -m monitor scan initial.json --save state.json < examples/a.csv
python3 -m monitor scan state.json --save state.json < examples/b.csv
~~~

Chunk A has no alarms. The saved upward balance on x triggers a high signal at second 7. A fourteen-second hole resets y at second 20. Its low signal follows two seconds later. Each event is a JSON line.

* Learn accepts at least five quiet observations per channel. Center is the median, scale is 1.4826 times median absolute deviation with a floor of 0.01. Set --floor to match the instrument resolution. The default slack is half a scale unit and the limit is five units. The simulation above uses known unit variance.
* Scan expects a header in every chunk and strictly increasing integer seconds within each channel. Interleaving is allowed. A gap strictly larger than --max-gap (default 5) clears the two balances before consuming the new reading. Missing values and unknown channels fail the chunk.
* State includes configuration, last timestamp, sample counter and both balances. The scanner spools events to disk, validates the entire chunk, replaces the checkpoint, then prints events. A broken output pipe can lose notifications after that replacement. Keep separate input and output checkpoints when replay matters.

For a fixed reference and no timestamps use cusum.alarms directly. Python 3.10+ and the standard library are enough. Run `python3 -m unittest` to check restart equivalence and failure recovery.
