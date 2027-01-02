# Stock Scout AI — V1.1 Signal Research Package

Additive, research-only package. It does **not** modify V1 production scoring, portfolio, DB schema, dashboard, monitoring or GitHub Actions.

## V1 baseline preserved
- Trend 30%
- Momentum 25%
- RSI 15%
- Volume 15%
- Breakout 15%
- Stop 1.5 × ATR14
- Target 3 × ATR14
- RR 2:1

## Files
- `analysis/signal_research.py` — closed-trade diagnostics
- `analysis/historical_backtest.py` — historical candidate simulation
- `tests/` — unit tests
- `notebooks/V1_1_Backtest.ipynb` — notebook to run the research

## Important limitation
`top10` contains only the historical Top-10 snapshots, not the complete S&P 500 candidate universe. Results must therefore be described as a Top-10 historical research backtest, not a full scanner-level backtest.

## Preservation
Copy only these new paths into the existing repository. Do not overwrite existing production files.
