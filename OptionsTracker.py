#delta-hedged options tracker
import os
import yfinance as yf
import pandas as pd
import numpy as np
import scipy
from datetime import date
from datetime import datetime
from scipy.stats import norm

spy = yf.Ticker("SPY")
POSITION_STRIKE = 717.0
VALUATION_DATE = date.today()
#VALUATION_DATE = date(2026, 12, 3)

hist = spy.history(period="1d")

#print(hist)  # daily prices (Open, High, Low, Close, Volume)

price = hist["Close"].iloc[-1] # latest price

#print(spy.options)               # tuple of available expiry dates as strings
chain = spy.option_chain("2026-12-18")


ATM_call = chain.calls[chain.calls["strike"] == POSITION_STRIKE].iloc[0]
callMidPrice = (ATM_call["ask"] + ATM_call["bid"]) / 2

#atm_strike = ATM_call["strike"]  strike today
atm_strike = POSITION_STRIKE

#print(atm_strike)

ATM_put = chain.puts[chain.puts["strike"] == atm_strike].iloc[0] #if not puts existed at the strike this would crash
putMidPrice = (ATM_put["ask"] + ATM_put["bid"]) / 2

def BlackScholes(S,K,T,r,q,vol):
    """Return (call, put, vega) prices under Black-Scholes with dividend yield q."""
    d1 = (np.log(S / K) + (r - q + 0.5 * vol**2) * T) / (vol * np.sqrt(T))
    d2 = d1 - vol * np.sqrt(T)

    call = S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    put  = K * np.exp(-r * T) * norm.cdf(-d2) - S * np.exp(-q * T) * norm.cdf(-d1)

    vega = S * np.exp(-q * T) * norm.pdf(d1) * np.sqrt(T)

    delta_call = np.exp(-q * T) * norm.cdf(d1)
    delta_put = np.exp(-q * T) * (norm.cdf(d1) - 1)

    gamma = (np.exp(-q * T) * norm.pdf(d1) )/ (S * vol * np.sqrt(T))

    decay = -S * np.exp(-q * T) * norm.pdf(d1) * vol / (2 * np.sqrt(T))

    call_theta = (decay
                  - r * K * np.exp(-r * T) * norm.cdf(d2)
                  + q * S * np.exp(-q * T) * norm.cdf(d1))

    put_theta = (decay
                 + r * K * np.exp(-r * T) * norm.cdf(-d2)
                 - q * S * np.exp(-q * T) * norm.cdf(-d1))


    return call, put, vega, gamma, delta_call, delta_put, call_theta, put_theta

def implied_vol(market_price,S,K,T,r,q, option_type = "call"):
    idx = 0 if option_type == "call" else 1
    n_iter = 0
    vol = 0.24
    prices = BlackScholes(S, K, T, r, q, vol)
    vega = prices[2]
    gap = (prices[idx] - market_price) # for a call
    print("start gap:", gap, " market_price:", market_price)
    while(abs(gap) > 0.0001 and n_iter < 100):
        n_iter+=1
        vol = vol - (gap/vega)
        prices = BlackScholes(S, K, T, r, q, vol)
        vega = prices[2]
        gap = prices[idx] - market_price

    return vol



S = price
K = POSITION_STRIKE # Fixed strike we will be using
T = (date(2026, 12, 18) - VALUATION_DATE).days / 365          # years to expiry (update daily, or compute from dates)
r = 0.04              # placeholder US short rate: check the current figure
q = 0.012             # approx SPY dividend yield: check later
vol = 0.24            # from estimate

call, put, vega, gamma, delta_call, delta_put, call_theta, put_theta = BlackScholes(S, K, T, r, q, vol) #estimate of market prices and vega

# put-call parity check: these two numbers should match
print("C - P:", round(call - put, 4))
print("S e^-qT - K e^-rT:", round(S * np.exp(-q * T) - K * np.exp(-r * T), 4))


iv_call = implied_vol(callMidPrice,S,K,T,r,q)
iv_put = iv_put = implied_vol(putMidPrice, S, K, T, r, q, option_type="put")

call, _, vega_c, gamma_c, delta_call, _, call_theta, _ = BlackScholes(S, K, T, r, q, iv_call)
_, put, vega_p, gamma_p, _, delta_put, _, put_theta    = BlackScholes(S, K, T, r, q, iv_put)

print("BS call:",call,"Market mid:",callMidPrice,"yfinance Implied volatility", ATM_call["impliedVolatility"] ,"Estimated implied volatility", iv_call)

print("Call IV:", iv_call, " Put IV:", iv_put, " yfinance put IV:", ATM_put["impliedVolatility"] , " Call theta:", call_theta," Put theta", put_theta)

print("Call delta:", delta_call, " Put delta:", delta_put, " Diff:", delta_call - delta_put, " e^-qT:", np.exp(-q*T))
print("Gamma:", gamma_c + gamma_p, " Straddle delta change per $1 (shares):", 100 * (gamma_c + gamma_p))
print("Straddle theta per day:", (call_theta + put_theta) / 365)

row = {
    "timestamp": VALUATION_DATE.strftime("%Y-%m-%d"),
    "spy": S, "strike": K, "T": T, "r": r, "q": q,
    "call_bid": ATM_call["bid"], "call_ask": ATM_call["ask"],
    "put_bid": ATM_put["bid"],   "put_ask": ATM_put["ask"],
    "call_mid": callMidPrice, "put_mid": putMidPrice,
    "iv_call": iv_call, "iv_put": iv_put,
    "delta_call": delta_call, "delta_put": delta_put,
    "gamma_call": gamma_c, "gamma_put": gamma_p,
    "theta_call": call_theta, "theta_put": put_theta,
    "vega_call": vega_c, "vega_put": vega_p,
}

file = "snapshots.csv"
pd.DataFrame([row]).to_csv(file, mode="a", header=not os.path.exists(file), index=False)