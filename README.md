# Delta-Hedged Options Tracker

A Python project that followed a real SPY options position on live market data from purchase to expiry, delta-hedged it daily, and broke down each day's P&L into its Greek components.

**Position:** long one at-the-money SPY straddle (717 call + 717 put), expiring 18 December 2026, opened 25 November 2026. The expiry was chosen so the December FOMC meeting fell inside the option's life.

![Cumulative P&L, hedged vs unhedged](pnl_chart.png)

## Results

| | Total P&L (per contract) |
|---|---|
| Unhedged straddle | **-$2,542** |
| Delta-hedged straddle | **-$103** |

- SPY closed at **727.39** at expiry, so the straddle settled at **$10.39** against roughly **$35.81** paid.
- **Hedging saved about $2,440.** Unhedged, the straddle drifted into large directional exposure (at times equivalent to ±50–90 shares of SPY), so its result depended on where SPY happened to finish. Daily delta hedging removed that, leaving a pure volatility position.
- **The hedged result matches theory.** A delta-hedged long option earns money only if realised volatility exceeds the implied volatility paid. SPY's realised volatility over the period was **about 21%**, against an implied vol of **about 22–25%** at purchase, so a small loss (about 3% of the premium) is what you'd expect.
- The largest gamma gains came on the biggest moves (-$11 on 4 Dec, -$21 on 10 Dec, +$23 on 17 Dec). Almost exactly paid for the accumulated theta and the vega losses.

### Notable events
- **Steady uptrend (late Nov):** modest daily moves, below the roughly $9/day breakeven implied by the option's vol, so theta outweighed gamma and the hedged position lost money. The unhedged straddle did better, because it benefits from total distance travelled rather than daily moves.
- **FOMC (9 Dec):** instead of the usual post-event vol crush, the Fed delivered a hawkish surprise (a 25bp hike, with more signalled) and implied volatility *rose*.
- **Reversals (4, 10 and 17 Dec):** large moves against the accumulated position, where the hedge paid off. On 17 Dec, SPY rallied $23: the unhedged straddle lost $1,528 while the hedge gained $2,000.

## How it works

1. **Daily snapshot** (`OptionsTracker.py`): pulls SPY's price and the option chain via `yfinance`, and saves the raw bid/ask prices to `snapshots.csv`. Raw data is never edited.
2. **Recalculation** (`rebuild.py`): for every saved day, recomputes time to expiry, solves for implied volatility with a **Newton–Raphson** solver, and computes **Black–Scholes Greeks**. Writes `snapshots_rebuilt.csv`. Any modelling fix can be rerun across the full history.
3. **P&L analysis** (`pnl.py`):
   - decomposes each day's straddle P&L with a Taylor expansion: `ΔV ≈ Δ·dS + ½·Γ·dS² + Θ·dt + 𝒱·dσ + unexplained`
   - simulates **threshold-based delta hedging** with SPY shares (re-hedge when net delta exceeds ±10 shares), including transaction costs
   - settles the position at expiry at intrinsic value, and saves `pnl_daily.csv` and `final_result.csv`
4. **Chart** (`chart.py`): cumulative hedged vs unhedged P&L.

The Greek decomposition explained most days' P&L to within about $0.50 per share (most days under $0.20). The hedged P&L reconciles with the gamma + theta + vega terms.

## Modelling problems found and fixed

- **Stale in-the-money quotes.** `yfinance` quotes for in-the-money options were often wide or stale (one day a call was quoted about $3.50 below fair value; later a put was quoted below its intrinsic value). Implied vol is therefore taken each day from the **out-of-the-money** option, and the in-the-money leg is **marked to model** using that vol.
- **Discrete dividend.** SPY's December ex-dividend date coincided with expiry. Modelling it as a continuous 1.2% yield made call and put implied vols disagree by up to ~6 vol points. Modelling it as a discrete cash dividend brought them within about 1 point.

## Limitations

- Black–Scholes assumptions: constant volatility (no smile or skew), no jumps, European exercise (SPY options are American)
- Dividend amount estimated (~$1.95); risk-free rate held at 4% (the Fed hiked mid-period)
- Daily close-to-close snapshots only: one day missed (15 Dec), and intraday moves are not captured
- The Taylor decomposition breaks down for very large moves near expiry (unexplained +$1.14 on 17 Dec)
- Switching the reference vol between call and put on days SPY crosses the strike adds noise
- Free, unofficial data source; one position over 2 weeks month, so a single example, not a statistical result

## Possible extensions

- Back out the implied forward from put–call parity rather than estimating the dividend
- Intraday snapshots, and a comparison of hedging frequencies and thresholds
- Repeat over many expiries to measure the volatility risk premium statistically

## Tech

Python, pandas, NumPy, SciPy, matplotlib, yfinance
