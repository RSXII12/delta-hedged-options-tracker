import pandas as pd
import matplotlib.pyplot as plt

daily = pd.read_csv("pnl_daily.csv")
final = pd.read_csv("final_result.csv")

dates = pd.to_datetime(daily["timestamp"]).tolist()
unhedged = daily["cum_unhedged"].tolist()
hedged = daily["cum_hedged"].tolist()

# adding the expiry point from final_result.csv
dates.append(pd.to_datetime(final["expiry"].iloc[0]))
unhedged.append(final["total_unhedged"].iloc[0])
hedged.append(final["total_hedged"].iloc[0])

plt.plot(dates, hedged, label = "hedged", marker = "o")
plt.plot(dates, unhedged, label = "unhedged", marker = "o")
plt.axhline(0, color="grey", linewidth=1, linestyle="--")
plt.xlabel("Date")
plt.ylabel("Cumulative P&L ($ per contract)")
plt.title("Long 717 SPY straddle: cumulative P&L, hedged vs unhedged")
plt.legend()
plt.show()