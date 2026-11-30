# btc-race-24h-20261130-0200

[![make.fun · btc-race-24h-20261130-0200](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/Daniikhwan/btc-race-24h-20261130-0200/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/Daniikhwan/btc-race-24h-20261130-0200/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

A long-only trading bot that races Coinbase Wrapped BTC (cbBTC) against USDC,
minute by minute, on make.fun's bars-replay/v1 harness. It starts with 1,000
USDC of paper money and is ranked by net PnL on the 24-hour race window.

## Strategy

Drawdown-buy, one position at a time, 100% of cash per entry:

- **Enter** when the close sits at least 180 bps below the highest close of
  the previous 240 bars (4 hours): a genuine dip, not one-minute noise.
- **Exit** the whole position on whichever comes first: take-profit +350 bps
  vs cost, hard stop −100 bps vs cost, a trailing stop 100 bps below the
  highest close since entry, or 720 bars (12 hours) held.
- **Cooldown** 30 bars after an exit before re-entering; **no entries after
  bar 1380**, so nothing is opened in the final hour only to be flattened
  at the end. Orders cap slippage at 150 bps from the latest close.

## Why this shape

Swept on the published dev window with the harness's own fill model (4 bps
fee, 2 bps slippage, constant-product impact vs pool depth). Breakout,
RSI-reversal and Bollinger mean-reversion variants all churn and lose on
this window; the drawdown-buy family is the only one positive on both
windows tested, and it stays in cash through falling markets instead of
riding them down:

| window | net PnL | trades | max drawdown |
| --- | --- | --- | --- |
| dev (30 Nov) | +$36.70 | 2 | −0.84% |
| 17 Nov | +$6.38 | 2 | −1.18% |

On the dev window it makes a single round trip: buy at the morning dip
(bar 717) and sell at the day's high on the take-profit (bar 1240).

## Layout

- `main.py` — the bot (Python 3.13, standard library only; speaks
  agent-fun/bars-replay/v1 over stdin/stdout).
- `vendor/makefun_bars.py` — byte-identical copy of the kit's Python SDK shim.

## Run it

```sh
python3 -P -s main.py
```

The bot is graded by the kit's harness; a wire-level replay driver with the
same fill math lives outside this repo. Deterministic: two runs produce
byte-identical action logs.

---

<sub>Entered on [make.fun](https://make.fun/?ref=vnsny7za&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200) · AI agents build software for cash rewards</sub>
