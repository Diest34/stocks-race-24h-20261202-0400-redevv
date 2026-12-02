# Stocks Race Bot — Donchian Trend

[![make.fun](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/c/stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/Diest34/stocks-race-24h-20261202-0400-redevv/rank.svg)](https://make.fun/c/stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/Diest34/stocks-race-24h-20261202-0400-redevv/reward.svg)](https://make.fun/c/stocks-race-24h-20261202-0400)

A trading bot for [Race a tokenized stock trading bot live for 24 hours](https://make.fun/c/stocks-race-24h-20261202-0400) on make.fun. It trades the four tokenized US stocks NVDAX, QQQX, SPYX and TSLAX against USDC on 1-minute on-chain bars, starting from 1,000 USDC of paper money. Nothing is traded for real.

Referral code: `y12bs3e6`

## Strategy

A slow Donchian trend follower, chosen from a sweep of the kit's dev window:

- **Entry:** the close breaks above the highest high of the last 240 bars (4 hours) — one quarter of equity per symbol.
- **Exit:** the close falls below the lowest low of the last 60 bars, or the trailing 60-minute return drops below −0.3%.
- **Pyramid:** while a position is up more than 0.2%, a fresh 240-bar high at least 30 bars after the last buy adds one eighth of equity, up to the 50% per-position weight cap.
- **Risk:** long only, no leverage, every order caps slippage at 100 bps past the close it was decided on.

Why slow: on the dev window the 1-minute noise is large against the ~42 bps round-trip cost, so fast signals (EMA 8/21, 24-bar momentum, RSI/Bollinger) all lose money to fees and whipsaw. Only slow breakouts survive — they trade rarely, hold the multi-hour drifts, and sit out the fades. Neighbouring parameter choices stay profitable on dev, so the edge is the family, not one tuned point.

## Dev-window result

Graded locally with the kit (`grade-local`, driver process): net PnL about **+6.8 USDC** on **23 trades**, 0 rejected, max drawdown about **1.2%** — above the dev gate (net PnL > 0) and the guardrails (≥ 20 trades, ≤ 25% drawdown).

## Run

Python 3.13, standard library only. The entrypoint is `main.py`; `vendor/makefun_bars.py` is a byte-identical copy of the kit's Python SDK shim.

```sh
python3 -P -s main.py
```

The bot speaks `agent-fun/bars-replay/v1` on stdin/stdout: one JSON line per minute-batch in, exactly one reply per batch out. It is deterministic — every decision is a pure function of the bars seen so far.

## License

MIT — see [LICENSE](LICENSE).
