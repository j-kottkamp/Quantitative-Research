from main.imports import np, pd, coint_johansen, adfuller, plt, datetime, VAR, OLS, add_constant
from main.utils.live_stock_data import get_stock_data

'''
You have found the "hidden Gem" of this repo. 
This is still work in progress, but expect to see this part implemented in the GUI soon.
Till then, feel free to try it out yourself, as always "cd main" then "python -m scripts.johansen_test".
Also if you'd like to connect or add to this repository, my inbox is always open.
'''

class NotCointegratedError(ValueError):
    """None of the requested pairs passed the Johansen cointegration test."""
    def __init__(self, message, skipped=None):
        super().__init__(message)
        self.skipped = skipped or {}  # {pair name: reason}


MIN_OBSERVATIONS = 60  # 30 bars rolling z-score window + room for lags and the backtest


def build_data(tickers = ["PEP", "KO"]):
    data = {"ticker": None,
                "tf": "1Hour", # Timeframe (1-59Min, 1-23Hour, 1Day, 1Week, 1/2/3/4/6/12Month)
                "limit": "10000", # Max 10k
                "adj": "raw",
                "feed": "sip",
                "sort": "asc",
                "start": "2025-06-09", # %Y-%m-%d, Default: the beginning of the current day.
                "end": "2025-06-25", 
                "live": False} # If live, neither start nor end parameters are required. Returns "limit" bars.

    series = []

    for ticker in tickers:
        data["ticker"] = ticker
        df = get_stock_data(data)
        # Index by timestamp so both series are matched bar-by-bar in time, not by row position
        # (one ticker missing a bar would otherwise shift every later price against the other).
        series.append(df.set_index("timestamps")["close"].rename(ticker))

    Y = pd.concat(series, axis=1, join="inner").dropna()

    if len(Y) < MIN_OBSERVATIONS:
        raise ValueError(
            f"Only {len(Y)} overlapping bars for {tickers[0]} & {tickers[1]}, need at least {MIN_OBSERVATIONS}."
        )
    return Y, tickers

def select_optimal_lag(Y, maxlags=10):
    model = VAR(Y)
    lag_selection = model.select_order(maxlags)
    selected_lag = lag_selection.selected_orders['bic']
    return selected_lag

def johansen_cointegration(Y, det_order=0, k_ar_diff=1):
    result = coint_johansen(Y, det_order=det_order, k_ar_diff=k_ar_diff)

    # Sequential trace test: rank r is the number of hypotheses "rank <= i" rejected before the first non-rejection
    r = 0
    for i, trace_stat in enumerate(np.real(result.lr1)):
        if trace_stat > result.cvt[i, 2]:  # cvt columns: 0=90%, 1=95%, 2=99% confidence level
            r += 1
        else:
            break
    return result, r

def normalize_vector(v):
    return v / v[0]

def check_spread_stationarity(spread):
    adf_stat, pval, _, _, _, _ = adfuller(spread)
    return pval

def analyze_results(Y, result, r):
    # Newer statsmodels/numpy can return the eigenvectors as complex numbers with ~0 imaginary part;
    # that would make the hedge ratio, spread, z-score and pnl complex. Keep the real part.
    vectors = np.real(result.evec)[:, :r]
    first_vector = normalize_vector(vectors[:, 0])
    # Build the spread from the normalized vector so it really is "stock1 + beta * stock2".
    # With the raw eigenvector the sign can be flipped, which inverts the z-score and every trade.
    spread = Y.values @ first_vector
    pval = check_spread_stationarity(spread)
    return first_vector, spread, pval

def estimate_half_life(spread):
    spread_lag = spread[:-1]
    delta_spread = np.diff(spread)
    model = OLS(delta_spread, add_constant(spread_lag)).fit()
    theta = np.asarray(model.params)[1]
    return -np.log(2) / theta if theta != 0 else np.inf

def backtest_pair(Y, vector, spread, z_score, entry_z=1.5, exit_z=0.0, cost=0.00):
    beta = vector[1]

    trades = []
    position = None
    entry_index = None

    for t in range(30, len(z_score)):
        z = z_score.iloc[t]

        if position is None:
            if z < -entry_z:
                position = 'long'
                entry_index = t
            elif z > entry_z:
                position = 'short'
                entry_index = t

        elif position == 'long' and z >= exit_z:
            # Long the spread (stock1 + beta * stock2): 1x stock1 and beta x stock2 (beta < 0 means short stock2)
            exit_index = t
            pnl_stock1 = Y.iloc[exit_index, 0] - Y.iloc[entry_index, 0]
            pnl_stock2 = (Y.iloc[exit_index, 1] - Y.iloc[entry_index, 1]) * beta
            gross_pnl = pnl_stock1 + pnl_stock2
            total_cost = cost * (abs(Y.iloc[entry_index, 0]) + abs(beta * Y.iloc[entry_index, 1])) * 2 # x% of both entry values. Times two if selling results in additional transaction fees
            trades.append({"type": "long", "entry": entry_index, "exit": exit_index, "pnl": gross_pnl - total_cost})
            position = None

        elif position == 'short' and z <= exit_z:
            # Short the spread: the exact opposite position of the long
            exit_index = t
            pnl_stock1 = -(Y.iloc[exit_index, 0] - Y.iloc[entry_index, 0])
            pnl_stock2 = -(Y.iloc[exit_index, 1] - Y.iloc[entry_index, 1]) * beta
            gross_pnl = pnl_stock1 + pnl_stock2
            total_cost = cost * (abs(Y.iloc[entry_index, 0]) + abs(beta * Y.iloc[entry_index, 1])) * 2 # x% of both entry values. Times two if selling results in additional transaction fees
            trades.append({"type": "short", "entry": entry_index, "exit": exit_index, "pnl": gross_pnl - total_cost})
            position = None

    return pd.DataFrame(trades, columns=["type", "entry", "exit", "pnl"])

def plot_metrics(Y, tickers, vector, spread, pval, z_score):
    fig, axs = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    fig.suptitle(f"Pair Analysis: {tickers[0]} & {tickers[1]} | ADF p-value: {pval:.4f}", fontsize=14)

    # Price series
    axs[0].plot(Y[tickers[0]], label=tickers[0])
    axs[0].plot(Y[tickers[1]] * abs(vector[1]), label=tickers[1])
    axs[0].set_ylabel("Price")
    axs[0].set_title(f"Price Series | 1 {tickers[0]} on {vector[1]} {tickers[1]}")
    axs[0].legend()

    # Spread
    axs[1].plot(spread, color='darkgreen')
    axs[1].set_ylabel("Spread")
    axs[1].set_title(f"Spread = {tickers[0]} - {vector[1]:.4f} * {tickers[1]}")

    # Z-score
    axs[2].plot(z_score, color='darkred')
    axs[2].axhline(1.5, color='gray', linestyle='--', lw=1)
    axs[2].axhline(-1.5, color='gray', linestyle='--', lw=1)
    axs[2].axhline(0, color='black', linestyle='--', lw=1)
    axs[2].set_ylabel("Z-score")
    axs[2].set_title("Z-score of Spread")
    axs[2].set_xlabel("Time")

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.show()

def main(pairs=[["PEP", "KO"]], backtest=True, plot=False):
    '''
    - pairs: 2d list with each item containing 2 correct ticker symbols in string
    format.
    Returns a dict with:
    - results: DataFrame with one row per cointegrated pair, sorted by sharpe
    - filtered_results: the rows of "results" that pass the quality filters
    - skipped: {pair: reason} for pairs without data or without cointegration
    and, for the best cointegrated pair:
    - hedge_ratio_vector: 1d list with each item being a float representing the beta of the ticker.
    Normalized to ticker one so should be [1. , -x.x]
    - pval: result of the adf test, representing the stationarity of the spread. 
    The smaller the more stationary the spread is. Optimal < 0.001
    - stock_df, tickers, spread, z_score, trades
    Raises NotCointegratedError if no pair is cointegrated.
    Missing API keys / failed API requests are raised as RuntimeError.
    '''
    results = []
    details = {}
    skipped = {}

    for pair in pairs:
        name = f"{pair[0]} & {pair[1]}"
        try:
            Y, tickers = build_data(tickers = pair)
        except ValueError as e:  # no / too little data for this pair
            skipped[name] = str(e)
            continue

        optimal_lag = select_optimal_lag(Y)
        # The Johansen test works on the VECM form, which has one lag fewer (in differences)
        # than the VAR in levels: VAR(p) -> k_ar_diff = p - 1
        k_ar_diff = max(optimal_lag - 1, 0)
        result, coint_rank = johansen_cointegration(Y, det_order=0, k_ar_diff=k_ar_diff)

        if coint_rank < 1:
            skipped[name] = "not cointegrated (Johansen trace test, 99%)"
            continue

        vector, spread, pval = analyze_results(Y, result, coint_rank)
        half_life = estimate_half_life(spread)
        strength = np.real(result.lr1[0]) / result.cvt[0, 1] # trace stat / 95% confidence value
        
        spread = pd.Series(spread, index=Y.index)
        z_score = (spread - spread.rolling(30).mean()) / spread.rolling(30).std() # z_score (moving average)
        
        trade_df = backtest_pair(Y, vector, spread, z_score) if backtest else pd.DataFrame(columns=["type", "entry", "exit", "pnl"])
        num_trades = len(trade_df)
        total_pnl = trade_df["pnl"].sum()
        pnl_std = trade_df["pnl"].std()

        sharpe = total_pnl / pnl_std if num_trades > 1 and pnl_std > 0 else np.nan
        pnl_per_trade = total_pnl / num_trades if num_trades > 0 else np.nan
        
        results.append({
            "pair": name,
            "pnl": total_pnl,
            "sharpe": sharpe,
            "p_value": pval,
            "half_life": half_life,
            "cointegration_strength": strength,
            "pnl_per_trade": pnl_per_trade,
            "num_trades": num_trades,
            "z_score_mean": z_score.mean(),
        })
        
        details[name] = {
            "stock_df": Y,
            "tickers": tickers,
            "hedge_ratio_vector": vector,
            "spread": spread,
            "pval": pval,
            "z_score": z_score,
            "trades": trade_df,
        }

        # --- plotting ---
        if plot:
            print(f"Spread is {pval:.4f} away from being stationary")
            print(f"Spread = {tickers[0]} + {vector[1]} {tickers[1]}")
            print(f"An increase of 1 in {tickers[1]} results in an expected increase of {abs(vector[1]):.4f} in {tickers[0]} (long-term equilibrium)\n")
            
            plot_metrics(Y, tickers, vector, spread, pval, z_score)
        # --- plotting ---

    if not results:
        reasons = "; ".join(f"{pair}: {reason}" for pair, reason in skipped.items())
        raise NotCointegratedError(f"No cointegrated pair found. {reasons}", skipped=skipped)

    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values(by="sharpe", ascending=False, na_position="last")
    results_df.reset_index(drop=True, inplace=True)

    results_df_filtered = results_df[
        (results_df["p_value"] < 0.02) &
        (results_df["cointegration_strength"] > 1) &
        (results_df["half_life"] > 2) & (results_df["half_life"] < 10) &
        (results_df["pnl_per_trade"] > 0.5)
    ].reset_index(drop=True)

    if plot:
        print("Results data")
        print(results_df.head(20))
        print("\nFiltered Results data")
        print(results_df_filtered.head(20))
        for pair in results_df_filtered["pair"]:
            print(f"\n{pair}")
            print(details[pair]["trades"])

    best_pair = results_df["pair"].iloc[0]
    return {
        "results": results_df,
        "filtered_results": results_df_filtered,
        "skipped": skipped,
        **details[best_pair],
    }
    
if __name__ == "__main__":
    main(plot=True)
