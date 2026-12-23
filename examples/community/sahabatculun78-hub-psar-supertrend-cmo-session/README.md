# PSAR + Supertrend + CMO session trend

Original long-only trend-continuation strategy in the Engine's version 2
strategy document format (`strategy.json`). It is not a parameter tweak of an
existing example: the entry requires agreement of two independent trend
indicators plus a momentum sign check inside a fixed UTC session window.

## Market and timeframe

- Instrument: `BTCUSDT` on the SIM venue (cash account, long only).
- Input: 1-minute bars (`bx-candle:v2/SIM/BTCUSDT/minute/1/last/provider`).

## Entry conditions (all must hold)

1. Supertrend (period 10, multiplier 3) direction is up (`ind.supertrend`
   `direction > 0`).
2. Parabolic SAR (step 0.02, maximum 0.2) direction is up (`ind.psar`
   `direction > 0`).
3. Chande Momentum Oscillator (period 14) is positive (`ind.cmo` `value > 0`),
   so entries are skipped while momentum still points down.
4. The bar time is inside 07:00–21:00 UTC (`cond.time.window`), avoiding the
   thinnest overnight hours.
5. Risk gates pass: 60-bar cooldown after a losing close
   (`risk.cooldown`), realised daily loss below 2% of balance
   (`risk.dailyLoss`), and fewer than 1 open position
   (`risk.maxPositions`).

Entry is a market buy, only when flat.

## Exit and risk rules

- Position size: 20% of balance per trade (`percentOfBalance` sizing).
- Protective stop: 2 × ATR(14) below entry (`risk.exit`, stop anchor
  `entry`, offset unit `atr`).
- Target: 2.5R (2.5 × the initial stop distance).
- Trail: stop moves to breakeven after 1R in profit, never loosens.
- Time stop: position is closed after 720 bars (12 hours) if neither stop
  nor target was hit.

All numeric values above are document parameters (`psarStep`, `psarMax`,
`stPeriod`, `stMult`, `cmoPeriod`, `stopAtr`, `targetR`, `sizePct`) and can
be overridden through `parameterOverrides` in `backtest.json`.

## Data

Generated sample data from the repository's own example generator, so any
reviewer can reproduce the exact dataset without a subscription:

```sh
dotnet run --project examples/Bytex.Examples -- write-sample-catalog ./catalog 20000
```

This writes the SIM BTCUSDT instrument and 20,000 synthetic 1-minute bars
(random walk, seed 7, start price 50,000, starting 2025-01-01T00:00:00Z)
into `./catalog`. Record the checksum of the generated catalog files with
`sha256sum catalog/*` when reporting results.

Engine commit used for the evidence run: `1fc822a0af00ba5a19b1e5385b5f201745c2f3e9`
(.NET 10.0.405, Ubuntu runner). Update this line if the result is regenerated
on a different commit.

## Reproduce

From the repository root:

```sh
dotnet run --project examples/Bytex.Examples -- write-sample-catalog ./catalog 20000
dotnet run --project src/Bytex.Cli -- documents validate \
  --document examples/community/sahabatculun78-hub-psar-supertrend-cmo-session/strategy.json \
  --catalog ./catalog
dotnet run --project src/Bytex.Cli -- backtest \
  --config examples/community/sahabatculun78-hub-psar-supertrend-cmo-session/backtest.json \
  --output ./reports
```

Starting balances are 1,000,000 USDT and 10 BTC on the SIM cash venue; fees
and fills use the Engine's SIM assumptions. The Engine writes
`reports/<run-id>/result.json`; the submitted `result.json` is that file
copied unchanged. Rerunning the same commands must reproduce the same
figures (fills, final account value in USDT, maximum drawdown in USDT).

## Result

Pending the evidence CI run: no figures are claimed here until the Engine
`result.json` from the configuration above is attached unchanged. Once
attached, check fills, final account value and maximum drawdown (USDT)
against `result.json`.
