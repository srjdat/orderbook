### Generated through codex so there may be issues in this README

```sh
python3 benchmarks/orderbook_throughput.py
```

The default is five trials of one million orders. Each trial starts with an empty book and rebuilds the same seeded sequence because matching mutates order volumes. The generator picks a buy or sell with equal probability, a price in one-cent increments from 99.50 through 100.50, and a quantity from 1 to 20. The overlapping price ranges exercise both resting orders and fills.

The clock covers the order submission loop, including any matching and trade message formatting inside `PlaceOrder`. Order generation, object construction, the dashboard, simulation delays, and explicit cancellation requests are outside the timed workload. The script prints elapsed time and orders per second for each trial, followed by the median throughput.

For a quick check or a different seed, use the command-line options.

```sh
python3 benchmarks/orderbook_throughput.py --orders 10000 --runs 2 --seed 7
```

## December 2, 2026 results

Five trials with the default settings on macOS arm64, using CPython 3.14.8 and the matching engine at `82079e2`.

| Run | Elapsed | Orders/sec |
| --- | ---: | ---: |
| 1 | 1.282 s | 780,036 |
| 2 | 1.264 s | 791,323 |
| 3 | 1.260 s | 793,670 |
| 4 | 1.252 s | 798,460 |
| 5 | 1.258 s | 795,097 |
| **Median** | | **793,670** |

The median is 5.1% above the previously reported 755,000 orders/sec. The earlier benchmark script is unavailable, so its order mix and timing method could not be verified.
