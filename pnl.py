import pandas as pd

df = pd.read_csv('snapshots_rebuilt.csv')

THRESHOLD = 10
COST_PER_SHARE = 0.01


df['straddle'] = df['call_val'] + df['put_mid']
df['actual'] = df['straddle'].diff() #This row minus previous row

df['dS'] = df['spy'].diff() #uses the previous row

df['delta_pnl'] = (df['delta_call'].shift(1) + df['delta_put'].shift(1)) * df['dS']

df['gamma_pnl'] = 0.5 * (df['gamma_call'].shift(1) + df['gamma_put'].shift(1)) * df['dS'] ** 2

df['days'] = pd.to_datetime(df['timestamp']).diff().dt.days

df['theta_pnl'] = ((df['theta_call'].shift(1) + df['theta_put'].shift(1))/365) * df['days']

df['vega_pnl'] = (df['vega_call'].shift(1) + df['vega_put'].shift(1)) * df['iv_put'].diff()

df['unexplained'] = df['actual'] - (df['delta_pnl'] + df['gamma_pnl'] + df['theta_pnl'] + df['vega_pnl'])

print(df[['timestamp','spy','straddle','actual','dS']])

print(df[['actual','dS','days','delta_pnl','gamma_pnl','theta_pnl','vega_pnl','unexplained']])

df['straddle_delta_shares'] = 100 * (df['delta_call'] + df['delta_put'])

hedge = []

#df['hedge'] = -round(df['straddle_delta_shares'])

#print(df['hedge'])

trade = []

hedge_pnl = []

hedged_pnl = []

cost = []
print("-----")
for i in range(len(df)):
    current_row = df.iloc[i]
    if i == 0:
        # open the hedge: cancel the straddle's delta
        t = -round(current_row['straddle_delta_shares'])
        hedge.append(t)
        trade.append(t)
        cost.append(abs(t) * COST_PER_SHARE)
        hedge_pnl.append(0.0)
        hedged_pnl.append(0.0)
        continue

    prev_hedge = hedge[-1]

    # 1. P&L on the hedge we held going into today's move
    h_pnl = prev_hedge * current_row['dS']

    # 2. is today's net delta outside the threshold?
    net_delta = current_row['straddle_delta_shares'] + prev_hedge
    if abs(net_delta) > THRESHOLD:
        t = -round(net_delta)
    else:
        t = 0

    c = abs(t) * COST_PER_SHARE

    # 3. record everything for today
    hedge.append(prev_hedge + t)
    trade.append(t)
    cost.append(c)
    hedge_pnl.append(h_pnl)
    hedged_pnl.append(100 * current_row['actual'] + h_pnl - c)

df['hedge'] = hedge
df['trade'] = trade
df['hedge_pnl'] = hedge_pnl
df['cost'] = cost
df['hedged_pnl'] = hedged_pnl
df['unhedged_pnl'] = 100 * df['actual']

df['hedged_pnl'] = df['hedged_pnl'] - df['cost'].where(df.index == 0, 0)   # include day-0 cost
df['cum_unhedged'] = df['unhedged_pnl'].fillna(0).cumsum()
df['cum_hedged'] = df['hedged_pnl'].cumsum()

print(df[['timestamp', 'straddle_delta_shares', 'hedge', 'trade',
          'hedge_pnl', 'cost', 'unhedged_pnl', 'hedged_pnl', 'cum_unhedged', 'cum_hedged']])