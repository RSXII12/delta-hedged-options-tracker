# rebuild.py - recompute T, implied vols and Greeks for every saved snapshot
# from the raw bid/ask prices in snapshots.csv. Writes snapshots_rebuilt.csv;
# the original snapshots.csv is never edited.
#
# Two modelling choices:
# 1. DIVIDEND: SPY pays a discrete December dividend, expected before/at expiry.
#    It's modelled as a cash dividend: S is reduced by the dividend's present
#    value and q = 0 (the "escrowed dividend" approach). This replaces the old
#    continuous 1.2% yield, which made call and put implied vols disagree.
# 2. OTM VOL: implied vol is taken from the OUT-OF-THE-MONEY option each day
#    (call if S < K, put if S >= K), whose quote is the more reliable. Greeks for
#    both legs use that vol, and the in-the-money leg is marked to model with it.
import numpy as np
import pandas as pd
from datetime import date
from scipy.stats import norm

EXPIRY = date(2026, 12, 18)
DIVIDEND = 1.95   # $ per share - placeholder; check SPY's declared December dividend when its available


def black_scholes(S, K, T, r, q, vol):
    """Return dict of call/put prices and Greeks (theta per year, vega per 1.00 vol)."""
    d1 = (np.log(S / K) + (r - q + 0.5 * vol**2) * T) / (vol * np.sqrt(T))
    d2 = d1 - vol * np.sqrt(T)
    disc_q, disc_r = np.exp(-q * T), np.exp(-r * T)
    decay = -S * disc_q * norm.pdf(d1) * vol / (2 * np.sqrt(T))
    return {
        "call": S * disc_q * norm.cdf(d1) - K * disc_r * norm.cdf(d2),
        "put": K * disc_r * norm.cdf(-d2) - S * disc_q * norm.cdf(-d1),
        "vega": S * disc_q * norm.pdf(d1) * np.sqrt(T),
        "gamma": disc_q * norm.pdf(d1) / (S * vol * np.sqrt(T)),
        "delta_call": disc_q * norm.cdf(d1),
        "delta_put": disc_q * (norm.cdf(d1) - 1),
        "theta_call": decay - r * K * disc_r * norm.cdf(d2) + q * S * disc_q * norm.cdf(d1),
        "theta_put": decay + r * K * disc_r * norm.cdf(-d2) - q * S * disc_q * norm.cdf(-d1),
    }


def implied_vol(market_price, S, K, T, r, q, option_type="call", guess=0.24):
    """Newton-Raphson; returns NaN if it fails to converge or goes non-positive."""
    vol = guess
    for _ in range(100):
        g = black_scholes(S, K, T, r, q, vol)
        gap = g[option_type] - market_price
        if abs(gap) < 1e-4:
            return vol
        if g["vega"] < 1e-8:
            return np.nan
        vol -= gap / g["vega"]
        if vol <= 0:
            return np.nan
    return np.nan


df = pd.read_csv("snapshots.csv")
df[["T", "q"]] = df[["T", "q"]].astype(float)

for i, row in df.iterrows():
    val_date = pd.to_datetime(row["timestamp"]).date()
    T = (EXPIRY - val_date).days / 365
    S, K, r = row["spy"], row["strike"], row["r"]
    q = 0.0                                   # dividend handled as cash instead
    S_eff = S - DIVIDEND * np.exp(-r * T)     # spot minus PV of the dividend

    call_mid = (row["call_bid"] + row["call_ask"]) / 2
    put_mid = (row["put_bid"] + row["put_ask"]) / 2

    iv_call = implied_vol(call_mid, S_eff, K, T, r, q, "call")
    iv_put = implied_vol(put_mid, S_eff, K, T, r, q, "put")

    # use the out-of-the-money leg's vol
    otm_leg = "call" if S < K else "put"
    iv_used = iv_call if otm_leg == "call" else iv_put
    g = black_scholes(S_eff, K, T, r, q, iv_used)

    # OTM leg at its market mid; ITM leg marked to model with the OTM vol
    call_val = call_mid if otm_leg == "call" else g["call"]
    put_val = put_mid if otm_leg == "put" else g["put"]

    df.loc[i, ["T", "q", "call_mid", "put_mid", "iv_call", "iv_put"]] = [T, q, call_mid, put_mid, iv_call, iv_put]
    df.loc[i, "otm_leg"] = otm_leg
    df.loc[i, ["iv_used", "call_val", "put_val"]] = [iv_used, call_val, put_val]
    df.loc[i, ["delta_call", "delta_put"]] = [g["delta_call"], g["delta_put"]]
    df.loc[i, ["gamma_call", "gamma_put"]] = [g["gamma"], g["gamma"]]
    df.loc[i, ["theta_call", "theta_put"]] = [g["theta_call"], g["theta_put"]]
    df.loc[i, ["vega_call", "vega_put"]] = [g["vega"], g["vega"]]

df.to_csv("snapshots_rebuilt.csv", index=False)
pd.set_option("display.width", 200)
print(df[["timestamp", "spy", "otm_leg", "call_mid", "call_val", "put_mid", "put_val",
          "iv_call", "iv_put", "iv_used"]].round(4).to_string())