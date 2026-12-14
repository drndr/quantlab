# Interest rates

`fed_funds.csv` is the daily effective federal funds rate (% a year), FRED series
[DFF](https://fred.stlouisfed.org/series/DFF), exactly as FRED's CSV download gives it. The
backtest charges overnight swap on long positions at this rate plus a broker margin
(`costs.swap_long_over_fed_funds` in the config; see `src/quantlab/engine/swap.py`).

Runs past the end of the file use the last rate and warn after two weeks. To update it, from the repo root:

```powershell
Invoke-WebRequest "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFF&cosd=2018-12-01" -OutFile data/rates/fed_funds.csv
```
