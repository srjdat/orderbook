from datetime import datetime
import random
from threading import Event, Lock

from OrderBook import OrderBook
from BuyOrSellEnum import BuyOrSell
from Order import Order

MIN_SIMULATED_PRICE = 0.01
mid_price: float = 100 # base mid price
order_id = 0

# random names for the transaction feed (techaracters)
name_list: list[str] = ['Techur', 'Tekur', 'Telur', 'Tefur', 'Tecur', 'Tequr', 'Tepur', 'Temur', 'Tehur', 'Tegur', 'Tedur', 'Tesur', 'Tewur', 'Tenur', 'Tebur']
order_output_list: list[str] = []
book_lock = Lock()

def submit_order(orderbook: OrderBook, side: BuyOrSell, price: float, volume: int, client: str) -> Order:
    """Place a manual or simulated order while the caller holds book_lock."""
    global order_id

    order_id += 1
    order = Order(order_id, datetime.now(), side, price, volume, client)
    trade = orderbook.PlaceOrder(order)
    if trade:
        order_output_list.append(trade)
        # a fill can leave the opposing heap with only stale prices
        if side == BuyOrSell.BUY:
            orderbook.best_ask()
        else:
            orderbook.best_bid()
    return order


def simulate(orderbook: OrderBook, stop_event: Event, resume_event: Event, speed: float | None = None, aggressiveness: float | None = None):
    """Start orderbook simulation with random generated orders and random chance of aggressive orders."""
    global mid_price

    while not stop_event.is_set():
        resume_event.wait()

        with book_lock:
            if stop_event.is_set():
                break
            if not resume_event.is_set():
                continue

            # move the mid price up or down by a small random amount
            mid_price = max(MIN_SIMULATED_PRICE, mid_price + random.gauss(0, .1))
            # randomly get whether buy or sell
            side = BuyOrSell.BUY if random.randint(0, 1) == 0 else BuyOrSell.SELL
            # draw order volume from a lognormal distribution and keep at least one share
            # increase sigma to get more variation in order sizes
            volume = max(1, round(random.lognormvariate(mu=2.3, sigma=.5)))

            # get a random offset between 0 and 0.9 for orders priced around the mid price
            offset_amount = random.uniform(0, .9)
            aggressive = random.randint(1, 10) < 5 # 40 percent chance for an aggressive order

            price = None
            if aggressive and side == BuyOrSell.BUY: # aggressive buy targets the lowest live ask
                price = orderbook.best_ask()
            elif aggressive and side == BuyOrSell.SELL: # aggressive sell targets the highest live bid
                price = orderbook.best_bid()
            if price is None: # passive order or no live quote, so price around the mid price
                offset = -offset_amount if side == BuyOrSell.BUY else offset_amount
                price = max(MIN_SIMULATED_PRICE, mid_price + offset)


            submit_order(orderbook, side, price, volume, random.choice(name_list))

        # wait up to 200 ms between orders and wake immediately on stop
        stop_event.wait(.2)


def main():
    resume_event = Event()
    resume_event.set()
    simulate(OrderBook(), Event(), resume_event)
    pass

if __name__ == "__main__":
    main()
