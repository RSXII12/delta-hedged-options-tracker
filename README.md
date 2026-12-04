# Delta-Hedged Options Tracker

A Python project that tracks a real SPY options position on live market data, delta-hedges it daily, and breaks down each day's P&L into its Greek components.

**Position:** long one at-the-money SPY straddle (717 strike, expiring 18 December 2026), opened 25 November 2026. The expiry was chosen so the December FOMC meeting falls inside the option's life.

## What it does

1. **Daily snapshot** (`OptionsTracker.py`): pulls SPY's price and the option chain via `yfinance` and saves the raw bid/ask prices to `snapshots.csv`.
2. **Recalculation** (`rebuild.py`): for every saved day, recomputes time to expiry, solves for implied volatility with a **Newton–Raphson** solver, and computes **Black–Scholes Greeks** (delta, gamma, theta, vega) with a dividend yield. Writes `snapshots_rebuilt.csv`.
3. **P&L analysis** (`pnl.py`):
   - decomposes each day's straddle P&L using a Taylor expansion:
     `ΔV ≈ Δ·dS + ½·Γ·dS² + Θ·dt + 𝒱·dσ + unexplained`
   - simulates **threshold-based delta hedging** with SPY shares (re-hedge when net delta exceeds ±10 shares), including transaction costs
   - compares hedged and unhedged P&L

Raw data is never edited. Any fix to the calculations can be rerun across the full history.

## Findings so far

- Over the first week, SPY rose about $22 in a steady trend of modest daily moves, below the roughly $9/day breakeven implied by the option's volatility. Theta outweighed gamma, and falling implied volatility made vega the largest loss.
- The **unhedged** straddle outperformed the **hedged** one. Hedging resets delta daily, so a hedged straddle profits from daily volatility, while an unhedged one profits from total distance travelled.
- The Greek decomposition explains almost all of the daily P&L (the unexplained part is mostly under $0.20 per share), and the hedged P&L reconciles with the gamma + theta + vega terms.

## Data-quality issue found and fixed

`yfinance` quotes for the in-the-money call became unreliable (bid–ask spreads of $2–4, and on one day a quote around $3.50 below fair value), which made its implied vol collapse and distorted the Greeks and hedge decisions. I now take implied vol from the liquid, out-of-the-money put and **mark the call to model** using that vol. This cut the unexplained P&L on the affected day from about $2.60 to $0.05.

## Limitations

- Black–Scholes assumptions: constant volatility (no smile or skew), no jumps, European exercise (SPY options are American)
- Dividends modelled as a continuous yield rather than discrete payments, which causes call/put implied vol mismatches
- Daily snapshots only, so moves within the day are missed
- Free, unofficial data source with occasional stale quotes
- One position over one month, so this is a single example rather than a statistical result

## Next steps

- Back out the implied forward from put–call parity, so call and put vols agree
- Intraday snapshots, and a comparison of hedging frequencies and thresholds
- Realised vs implied volatility analysis and charts, including the FOMC vol crush

## Tech

Python, pandas, NumPy, SciPy, yfinance
