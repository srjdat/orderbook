from math import isfinite

import plotly.graph_objects as go
import Simulation # won't trigger the entire file since we have the if __name__ == "__main__": block at the end

from dash import Dash, Input, Output, State, callback, ctx, dcc, html, dash_table
from OrderBook import OrderBook
from Simulation import simulate
from threading import Thread, Event
from BuyOrSellEnum import BuyOrSell

# manual orders and the simulation share this book
ob = OrderBook()
stop_event = Event()
resume_event = Event()
thread: Thread | None = None

app = Dash()

manual_input_style = {'width':'100%', 'height':'34px'}

app.layout = [
    html.Div(
        children=[
            html.H1(children='Order Book', style={'textAlign':'center'}),
            html.Div(
                # make three columns
                children=[ # list of bid and ask prices
                    html.Div(
                        children=[
                            html.Div(children='Market Depth', style={'margin-top':'5px', 'margin-bottom':'5px'}), # title
                            html.Div( # chart of the lists
                                children=[
                                    dash_table.DataTable( # ask table
                                        id='depth-table',
                                        data=[],
                                        style_cell={
                                            'textAlign':'center',
                                            'padding':'0px 12px'   # top/bottom 0, left/right 12px
                                        },
                                    )
                                ],
                                style={'flex':1, 'minHeight':0, 'overflowY':'auto', 'margin':'0 5px'}
                            )
                        ],
                        style={
                            'textAlign':'center',
                            'border':'2px solid black',
                            'borderRadius':'5px',
                            'display':'flex',
                            'flexDirection':'column',
                    }),
                    html.Div( # graph of the market depth
                        children=[
                            html.Div('Cumulative Depth', style={'margin-top':'5px'}),
                            html.Div(children='', style={'margin-y':'5px'}, id='mid-price'),
                            dcc.Interval(id='interval-tick', interval=200, n_intervals=0), # refresh interval is the same speed as the simulation speed
                            dcc.Graph(id='depth-chart', responsive=True, style={'flex':1, 'minHeight':0}),
                        ],
                        style={
                            'textAlign':'center',
                            'border':'2px solid black',
                            'borderRadius':'5px',
                            'display':'flex',
                            'flexDirection':'column',
                    }),
                    html.Div(
                        children=[
                            html.Div(
                                children=[
                                    html.Div(
                                        'Transaction History',
                                        style={
                                        'margin-top':'5px',
                                        'margin-bottom':'5px'
                                    }),
                                    dcc.Textarea(id='transactions',
                                        style={'width':'100%', 'flex':1, 'minHeight':0, 'boxSizing':'border-box', 'resize':'none'},
                                        value="",
                                        readOnly=True
                                    )
                                ],
                                style={
                                    'textAlign':'center',
                                    'border':'2px solid black',
                                    'borderRadius':'5px',
                                    'display':'flex',
                                    'flexDirection':'column',
                                    'padding':'0 4px 4px',
                                    'minHeight':0,
                                }
                            ),
                            html.Div(
                                children=[
                                    html.Div('Manual Order'),
                                    html.Div(
                                        children=[
                                            html.Div([
                                                html.Label('Price', htmlFor='manual-price'),
                                                dcc.Input(
                                                    id='manual-price',
                                                    type='text',
                                                    value='',
                                                    placeholder='price',
                                                    style=manual_input_style,
                                                ),
                                            ]),
                                            html.Div([
                                                html.Label('Quantity', htmlFor='manual-quantity'),
                                                dcc.Input(
                                                    id='manual-quantity',
                                                    type='text',
                                                    value='',
                                                    placeholder='quantity',
                                                    style=manual_input_style,
                                                ),
                                            ]),
                                        ],
                                        style={
                                            'display':'grid',
                                            'gridTemplateColumns':'repeat(2, minmax(0, 1fr))',
                                            'gap':'4px',
                                        },
                                    ),
                                    dcc.Store(id='manual-side'),
                                    html.Div(
                                        children=[
                                            html.Button('Bid', id='manual-bid', type='button', className='dash-button', n_clicks=0, **{'aria-pressed':'false'}),  # type: ignore
                                            html.Button('Ask', id='manual-ask', type='button', className='dash-button', n_clicks=0, **{'aria-pressed':'false'}),  # type: ignore
                                        ],
                                        role='group',
                                        **{'aria-label':'Order side'}, # type: ignore
                                        style={'display':'grid', 'gridTemplateColumns':'1fr 1fr', 'gap':'4px'},
                                    ),
                                    html.Button('Add Order', id='manual-add', type='button', className='dash-button', n_clicks=0),
                                    html.Div(id='manual-order-status', role='status'),
                                ],
                                style={
                                    'textAlign':'center',
                                    'border':'2px solid black',
                                    'borderRadius':'5px',
                                    'display':'flex',
                                    'flexDirection':'column',
                                    'gap':'6px',
                                    'padding':'8px 6px',
                                    'overflowWrap':'anywhere',
                                    'overflowY':'auto',
                                },
                            ),
                            html.Div( # simulation start, stop, speed, aggression, etc.
                                children=[
                                    html.Div(
                                        children='Simulation',
                                        style={
                                            'margin-top':'5px',
                                            'margin-bottom':'5px'
                                        }
                                    ),
                                    dcc.Button(
                                        id='start-button',
                                        n_clicks=0,
                                        children='Start',
                                        style={
                                            'margin-right':'5px',
                                            'width':'47.5%'
                                        }
                                    ),
                                    dcc.Button(
                                        id='stop-button',
                                        n_clicks=0,
                                        children='Stop',
                                        style={
                                            'width':'47.5%'
                                        }
                                    )
                                ],
                                style={
                                    'textAlign':'center',
                                    'border':'2px solid black',
                                    'borderRadius':'5px',
                                    'paddingBottom':'5px',
                                    'overflowY':'auto',
                                }
                            ),
                        ],
                        style={
                            'minWidth':0,
                            'display':'grid',
                            'gridTemplateRows':'minmax(0, 2fr) repeat(2, minmax(0, 1fr))',
                            'gap':'5px',
                        }
                    ),
                ],
                style={
                    'display':'grid',
                    'gridTemplateColumns':'1fr 3fr 1fr',
                    'gridTemplateRows':'minmax(0, 1fr)',
                    'gap':'5px',
                }
            )
        ],
        style={
            'height':'calc(100dvh - 16px)', # leave room for the page's top and bottom margins
            'display':'grid',
            'gridTemplateRows':'auto minmax(0, 1fr)',
        }
    )
]

@callback(
    Output('start-button', 'children'),
    Input('start-button', 'n_clicks'),
    Input('stop-button', 'n_clicks'),
    prevent_initial_call=True,
)
def run_simulation(_start_clicks: int, _stop_clicks: int):
    global thread, stop_event, resume_event

    with Simulation.book_lock:
        if ctx.triggered_id == 'stop-button':
            stop_event.set()
            resume_event.set() # wake a paused worker so it can stop
            return 'Start'

        if thread is None or stop_event.is_set() or not thread.is_alive():
            stop_event = Event()
            resume_event = Event()
            resume_event.set()
            thread = Thread(target=simulate, args=(ob, stop_event, resume_event), daemon=True)
            thread.start()
            return 'Pause'

        if resume_event.is_set():
            resume_event.clear()
            return 'Resume'

        resume_event.set()
        return 'Pause'


@callback(
    Output('manual-side', 'data'),
    Output('manual-bid', 'aria-pressed'),
    Output('manual-ask', 'aria-pressed'),
    Output('manual-bid', 'style'),
    Output('manual-ask', 'style'),
    Input('manual-bid', 'n_clicks'),
    Input('manual-ask', 'n_clicks'),
    prevent_initial_call=True,
)
def choose_manual_side(_bid_clicks: int, _ask_clicks: int):
    selected_style = {
        'backgroundColor':'var(--Dash-Fill-Interactive-Strong)',
        'color':'var(--Dash-Fill-Inverse-Strong)',
    }
    if ctx.triggered_id == 'manual-bid':
        return 'bid', 'true', 'false', selected_style, {}
    return 'ask', 'false', 'true', {}, selected_style


@callback(
    Output('manual-order-status', 'children'),
    Input('manual-add', 'n_clicks'),
    State('manual-price', 'value'),
    State('manual-quantity', 'value'),
    State('manual-side', 'data'),
    prevent_initial_call=True,
)
def add_manual_order(_clicks: int, price: str | None, quantity: str | None, side: str | None):
    if side not in ('bid', 'ask'):
        return 'Choose Bid or Ask.'

    price_error = 'Enter a positive price with up to two decimal places.'
    try:
        limit_price = float(price) # type: ignore
    except (TypeError, ValueError, OverflowError):
        return price_error
    if not isfinite(limit_price) or limit_price <= 0 or limit_price != round(limit_price, 2):
        return price_error

    quantity_error = 'Enter a positive whole number for quantity.'
    try:
        order_quantity = int(str(quantity))
    except ValueError:
        return quantity_error
    if order_quantity <= 0:
        return quantity_error

    order_side = BuyOrSell.BUY if side == 'bid' else BuyOrSell.SELL
    with Simulation.book_lock:
        order = Simulation.submit_order(ob, order_side, limit_price, order_quantity, 'Manual')
        if order.volume == order_quantity:
            status = 'resting'
        elif order.volume:
            filled = order_quantity - order.volume
            status = f'partially filled ({filled:,} filled, {order.volume:,} resting)'
        else:
            status = 'filled'

        unit = 'share' if order_quantity == 1 else 'shares'
        entry = f'Manual {side} #{order.order_id} {status}. Limit ${limit_price:,.2f} for {order_quantity:,} {unit}.'
        Simulation.order_output_list.append(entry)
        return entry

@callback(
    Output('depth-chart', 'figure'),
    Output('mid-price', 'children'),
    Output('transactions', 'value'),
    Output('depth-table', 'data'),
    Input('interval-tick', 'n_intervals'),
)
def refresh_display(n):
    with Simulation.book_lock:
        return build_display()


def build_display():
    global book_mid_price

    # book mid price
    bid_list = sorted([-item for item in ob._bestBid], reverse=True) # descending order
    ask_list = sorted(ob._bestAsk) # ascending order

    if bid_list and ask_list:
        for price in bid_list: # get the highest bid price
            volume = ob._volumeMap.get((price, BuyOrSell.BUY))
            if volume is not None:
                highest_bid = price
                break
        for price in ask_list: # get the lowers ask price
            volume = ob._volumeMap.get((price, BuyOrSell.SELL))
            if volume is not None:
                lowest_ask = price
                break

        book_mid_price = (highest_bid + lowest_ask) / 2 # if they both exist calculate the book mid price # type: ignore (what i'm doing here is bad practice to just ignore the unbound property of this but it's going to be bound to something )
    else:
        book_mid_price = Simulation.mid_price # if they don't exist fall back to the underlying price that i make the trades around

    # transactions
    order_output_str = "\n".join(reversed(Simulation.order_output_list[-40:]))

    return (build_cumulative_depth_chart(ob), f"mid {round(book_mid_price, 2)}", order_output_str, built_depth_table(ob))

def built_depth_table(ob: OrderBook):
    # bid price ask
    #     100   2
    #     99    3
    #     0.5
    # 2   98
    # 3   99

    bid_list = sorted([-item for item in ob._bestBid], reverse=True) # ascending order
    ask_list = sorted(ob._bestAsk) # descending order

    display_bid_list = [] # ascending
    display_bid_volume = []
    display_ask_list = [] # descending
    display_ask_volume = []

    i = 0
    for price in bid_list:
        if i == 10: break
        else:
            # check if this is stale price or not
            if ob._volumeMap.get((price, BuyOrSell.BUY)) is not None:
                display_bid_list.append(price)
                display_bid_volume.append(ob._volumeMap.get((price, BuyOrSell.BUY)))
                i += 1 # increment

    i = 0 # reset
    for price in ask_list:
        if i == 10: break
        else:
            # check if stale price
            if ob._volumeMap.get((price, BuyOrSell.SELL)) is not None:
                display_ask_list.append(price)
                display_ask_volume.append(ob._volumeMap.get((price, BuyOrSell.SELL)))
                i += 1 # increment

    display_ask_list = display_ask_list[::-1]
    display_ask_volume = display_ask_volume[::-1]

    if display_bid_list and display_ask_list:
        spread_val: float =display_ask_list[-1] - display_bid_list[0]
    else: spread_val = 0.0

    ask_rows = []
    bid_rows = []
    spread_row = []

    for price, volume in zip(display_ask_list, display_ask_volume):
        ask_rows.append({'bid_size':None, 'price':round(price,2), 'ask_size':volume})
    for price, volume, in zip(display_bid_list, display_bid_volume):
        bid_rows.append({'bid_size':volume, 'price':round(price,2), 'ask_size':None})
    spread_row = {'bid_size':'-', 'price':round(spread_val, 3), 'ask_size':'-'}

    rows = ask_rows + [spread_row] + bid_rows

    return rows

def build_cumulative_depth_chart(ob: OrderBook):

    # get bid and ask lists
    bid_list = sorted([-item for item in ob._bestBid], reverse=True) # reverse because this is going on the left
    ask_list = sorted(ob._bestAsk)

    # get cumulative depth
    bid_cumulative_list = []
    curr_vol = 0
    for price in bid_list: # bid cumulative depth
        volume = ob._volumeMap.get((price, BuyOrSell.BUY))
        if volume is None:
            continue  # no volume for this price
        curr_vol += volume
        bid_cumulative_list.append(curr_vol)
    curr_vol = 0 # set it back to 0
    ask_cumulative_list = []
    for price in ask_list: # ask cumulative depth
        volume = ob._volumeMap.get((price, BuyOrSell.SELL))
        if volume is None:
            continue  # no volume for this price
        curr_vol += volume
        ask_cumulative_list.append(curr_vol)

    # build final figure
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=bid_list,
            y=bid_cumulative_list,
            fill='tozeroy',
            line_shape='hv',
            line_color='green',
            name='Bids'
        ),
    )
    figure.add_trace(
        go.Scatter(
            x=ask_list,
            y=ask_cumulative_list,
            fill='tozeroy',
            line_shape='hv',
            line_color='red',
            name='Asks'
        ),
    )
    figure.add_vline(
        x=book_mid_price,
        line_width=2,
        line_dash="dash",
    )


    # keep mid_price at the middle of the graph
    # get cheapest bid price
    bid_window, ask_window = .5, .5
    if bid_list:
        for price in reversed(bid_list): # have to reverse it because it's in descending order right now and we want the smallest value here
            volume = ob._volumeMap.get((price, BuyOrSell.BUY)) # check if it's stale price
            if volume is not None:
                bid_window = max(.5, book_mid_price - price) # last one is the smallest
                break
    # get largest ask price
    if ask_list:
        for price in reversed(ask_list): # have to reverse it because it is in ascending order and we want the largest value here
            volume = ob._volumeMap.get((price, BuyOrSell.SELL)) # check if it's stale price
            if volume is not None:
                ask_window = max(.5, price - book_mid_price) # last one is the smallest
                break

    window = max(ask_window, bid_window) # get max of the two to keep mid price at the middle and not moving around
    figure.update_xaxes(range=[book_mid_price - window, book_mid_price + window])

    return figure


if __name__ == "__main__":
    app.run(debug=True, )
