"""Measure how quickly the order book accepts a repeatable stream of orders."""

import argparse
from datetime import datetime
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from BuyOrSellEnum import BuyOrSell
from Order import Order
from OrderBook import OrderBook


SIDES = (BuyOrSell.BUY, BuyOrSell.SELL)
PRICES = tuple(cents / 100 for cents in range(9_950, 10_051))
TIMESTAMP = datetime(2026, 1, 1)


def build_orders(count: int, seed: int) -> list[Order]:
    rng = Random(seed)
    return [
        Order(
            orderID=order_id,
            timestamp=TIMESTAMP,
            side=rng.choice(SIDES),
            price=rng.choice(PRICES),
            volume=rng.randint(1, 20),
            client="benchmark",
        )
        for order_id in range(1, count + 1)
    ]


def run_trial(count: int, seed: int) -> float:
    # Matching mutates order volumes, so every trial needs fresh objects.
    orders = build_orders(count, seed)
    book = OrderBook()
    place_order = book.PlaceOrder

    start = perf_counter()
    for order in orders:
        place_order(order)
    return perf_counter() - start


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orders", type=positive_int, default=1_000_000, help="orders per trial")
    parser.add_argument("--runs", type=positive_int, default=5, help="number of trials")
    parser.add_argument("--seed", type=int, default=42, help="random seed reused for each trial")
    args = parser.parse_args()

    print(f"{platform.python_implementation()} {platform.python_version()} | {platform.system()} {platform.machine()}")
    print(f"{args.runs} trial(s) × {args.orders:,} orders | seed {args.seed}", flush=True)

    rates = []
    for trial in range(1, args.runs + 1):
        seconds = run_trial(args.orders, args.seed)
        rate = args.orders / seconds
        rates.append(rate)
        print(f"Run {trial}  {seconds:.3f} s  {rate:,.0f} orders/s", flush=True)

    print(f"Median  {median(rates):,.0f} orders/s")


if __name__ == "__main__":
    main()
