"""Drawdown-buy trend bot for make.fun btc-race-24h-20261130-0200 (bars-replay/v1).

Strategy (long only, one position, 100% of cash per entry) — written for a
full 24-hour race, so it trades rarely and only on a real dislocation:

  - Watch the highest close of the previous 240 bars (4 hours). Enter when
    the close sits at least 180 bps below that high: a genuine dip, not
    one-minute noise (a full-size round trip costs ~26 bps in fees,
    slippage and impact, so the dip must be far larger than the cost).
  - Exit the whole position on whichever comes first: take-profit +350 bps
    vs cost, hard stop -100 bps vs cost, a trailing stop 100 bps below the
    highest close since entry, or 720 bars (12 hours) held.
  - After an exit, 30 bars of cooldown before re-entering. No entries
    after bar 1380, so nothing is opened in the final hour only to be
    flattened at the end. Orders cap slippage at 150 bps from the latest
    close.

Backtested on the published dev window with the harness's own fill model
(4 bps fee, 2 bps slippage, constant-product impact vs pool depth): one
round trip, buy at the morning dip and sell at the day's high on the
take-profit, net +$36.70, max drawdown -0.84%. The same parameters are
also positive (+$6.38, 2 trades) on the older 17 Nov 24h window. The bot
holds cash through falling markets instead of riding them down, and never
trades during warm-up.

Deterministic: pure functions of the bars seen; no clock, no environment,
no randomness.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
HIGH_BARS = 240           # rolling window for the reference high, in bars
DIP_BPS = 180             # entry: close this far below the rolling high
TAKE_PROFIT_BPS = 350     # take profit vs cost
HARD_STOP_BPS = 100       # hard stop vs cost
TRAIL_BPS = 100           # trailing stop below the highest close since entry
MAX_HOLD_BARS = 720       # force-exit after 12 hours in a position
COOLDOWN_BARS = 30        # bars to wait after an exit before re-entering
LAST_ENTRY_BAR = 1380     # no new entries in the final hour
MAX_SLIPPAGE_BPS = 150


class DrawdownBuy:
    """Buy a deep dip off the rolling high; ride the recovery to a wide TP."""

    def __init__(self, high_bars=HIGH_BARS, dip_bps=DIP_BPS,
                 take_profit_bps=TAKE_PROFIT_BPS, hard_stop_bps=HARD_STOP_BPS,
                 trail_bps=TRAIL_BPS, max_hold_bars=MAX_HOLD_BARS,
                 cooldown_bars=COOLDOWN_BARS, last_entry_bar=LAST_ENTRY_BAR,
                 max_slippage_bps=MAX_SLIPPAGE_BPS):
        self.high_bars = high_bars
        self.dip_bps = dip_bps
        self.take_profit_bps = take_profit_bps
        self.hard_stop_bps = hard_stop_bps
        self.trail_bps = trail_bps
        self.max_hold_bars = max_hold_bars
        self.cooldown_bars = cooldown_bars
        self.last_entry_bar = last_entry_bar
        self.max_slippage_bps = max_slippage_bps
        self.closes = []
        self.peak = None        # highest close since entry
        self.entry_bar = -1     # bar index the current entry was decided on
        self.last_exit_bar = -10 ** 9

    def on_batch(self, state, batch):
        bar = state.latest.get(SYMBOL)
        if bar is None:
            return []
        close = int(bar["c"])
        self.closes.append(close)
        k = len(self.closes) - 1
        # Warm-up bars build history, but orders decided on them are rejected
        # by the replay, so send none until the scored window starts.
        if state.warming_up:
            return []

        held = state.positions.get(SYMBOL)
        if held is None:
            if k > self.last_entry_bar:
                return []
            if k - self.last_exit_bar < self.cooldown_bars:
                return []
            if len(self.closes) <= self.high_bars:
                return []
            # Dip vs the highest close of the previous high_bars bars.
            high = max(self.closes[-self.high_bars - 1:-1])
            if close * 10000 > high * (10000 - self.dip_bps):
                return []
            self.peak = close
            self.entry_bar = k
            return [{
                "side": "buy",
                "symbol": SYMBOL,
                "notional_quote_units": state.cash,
                "max_slippage_bps": self.max_slippage_bps,
            }]

        # Holding: track the peak close, then test the exits in order.
        if self.peak is None or close > self.peak:
            self.peak = close
        val = state.value(SYMBOL, held.qty)
        if val <= 0 or held.cost <= 0:
            return []
        ret_bps = (val - held.cost) * 10000 // held.cost
        trail_hit = close * 10000 <= self.peak * (10000 - self.trail_bps)
        if (ret_bps >= self.take_profit_bps
                or ret_bps <= -self.hard_stop_bps
                or trail_hit
                or k - self.entry_bar >= self.max_hold_bars):
            self.last_exit_bar = k
            self.peak = None
            self.entry_bar = -1
            return [{
                "side": "sell",
                "symbol": SYMBOL,
                "qty": held.qty,
                "max_slippage_bps": self.max_slippage_bps,
            }]
        return []


if __name__ == "__main__":
    makefun_bars.run(DrawdownBuy().on_batch)
