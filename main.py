"""Donchian trend bot for the stocks-race 24h bars-replay competition.

Strategy (chosen from a sweep of the kit's dev window, validated against the
kit's own grade-local on the baselines first):

- Universe: the four xStocks NVDAX, QQQX, SPYX, TSLAX, 1-minute bars.
- Entry: the close breaks above the highest high of the last 240 bars
  (a 4-hour Donchian breakout), one quarter of equity per symbol.
- Exit: the close falls below the lowest low of the last 60 bars, or the
  trailing 60-minute return drops below -0.3% (a quick reversal exit).
- Pyramid: while a position is open and gaining more than 0.2%, a fresh
  240-bar high at least 30 bars after the last buy adds one eighth of
  equity, up to the 50% per-position weight cap.
- Every order caps slippage at 100 bps past the close it was decided on.
- Long only, no leverage, deterministic: every decision is a pure function
  of the bars seen so far (no clock, no randomness, no environment).

Why this shape: on the dev window the 1-minute noise is large against the
~42 bps round-trip cost, so fast signals (EMA 8/21, 24-bar momentum,
RSI/Bollinger) all lose money to fees and whipsaw. Only slow breakouts
survive: they trade rarely, hold the multi-hour drifts, and sit out the
fades. Neighbouring parameter choices (200-300 bar entry window, 45-75 bar
exit window, 15-60 bar pyramid cooldown) all stay profitable on dev, so the
edge is the family, not one tuned point.

Dev-window result (kit grade-local, driver process): net PnL about
+6.8 USDC on 23 trades, 0 rejected, max drawdown about 1.2%.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOLS = ("NVDAX", "QQQX", "SPYX", "TSLAX")
# Entry window: a 240-bar (4-hour) Donchian breakout.
N_IN = 240
# Exit window: the lowest low of the last 60 bars.
N_OUT = 60
# Quick reversal exit: trailing 60-minute return below this.
QUICK_N = 60
QUICK_THR = -0.003
# Pyramid: at least this many bars after the last buy of the symbol, and
# only while the position is up more than this. The add is one eighth of
# equity (half the entry size), so a pyramided position tops out at the
# 50% weight cap after at most two adds.
PYR_COOLDOWN = 30
PYR_MIN_GAIN = 0.002
MAX_SLIPPAGE_BPS = 100
MIN_NOTIONAL = 1_000_000

# Per-symbol bar history, oldest first, appended as batches arrive.
history = {sym: {"c": [], "h": [], "l": []} for sym in SYMBOLS}
last_buy_seq = {sym: -10 ** 9 for sym in SYMBOLS}


def on_batch(state, batch):
    """Decide this batch's orders from the bars that just closed."""
    for bar in batch["bars"]:
        sym = bar["symbol"]
        if sym not in history:
            continue
        history[sym]["c"].append(int(bar["c"]))
        history[sym]["h"].append(int(bar["h"]))
        history[sym]["l"].append(int(bar["l"]))
    if state.warming_up:
        return []

    orders = []
    cash = state.cash
    for sym in SYMBOLS:
        closes = history[sym]["c"]
        highs = history[sym]["h"]
        lows = history[sym]["l"]
        k = len(closes) - 1
        if k < N_IN:
            continue
        top = max(highs[k - N_IN:k])
        bottom = min(lows[k - N_OUT:k])
        close = closes[k]

        held = state.positions.get(sym)
        if held is not None:
            value_now = state.value(sym, held.qty)
            gain = value_now / held.cost - 1.0 if held.cost else 0.0
            ret60 = closes[k] / closes[k - QUICK_N] - 1.0
            if close < bottom or ret60 < QUICK_THR:
                orders.append({"side": "sell", "symbol": sym, "qty": held.qty,
                               "max_slippage_bps": MAX_SLIPPAGE_BPS})
                continue
            if (close > top and gain > PYR_MIN_GAIN
                    and state.seq - last_buy_seq[sym] >= PYR_COOLDOWN):
                amount = min(state.equity // 8, cash, state.weight_room(sym))
                if amount >= MIN_NOTIONAL:
                    orders.append({"side": "buy", "symbol": sym,
                                   "notional_quote_units": amount,
                                   "max_slippage_bps": MAX_SLIPPAGE_BPS})
                    cash -= amount
                    last_buy_seq[sym] = state.seq
            continue

        if close > top:
            amount = min(state.equity // 4, cash)
            if amount >= MIN_NOTIONAL:
                orders.append({"side": "buy", "symbol": sym,
                               "notional_quote_units": amount,
                               "max_slippage_bps": MAX_SLIPPAGE_BPS})
                cash -= amount
                last_buy_seq[sym] = state.seq
    return orders


makefun_bars.run(on_batch)
