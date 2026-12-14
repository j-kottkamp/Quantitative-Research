from main.imports import np, pd, plt, st, random
from main.utils.johansen_test import main, NotCointegratedError

MAX_RANDOM_ATTEMPTS = 10

class PairsTradingConfig:
    def __init__(self):
        self.ticker_1 = None
        self.ticker_2 = None
        self.random_pairs = [
        ["AAPL", "MSFT"], ["GOOG", "META"], ["CSCO", "JNPR"], ["INTC", "AMD"],
        ["KO", "PEP"], ["PG", "CL"], ["PM", "MO"], ["XOM", "CVX"],
        ["SLB", "HAL"], ["COP", "OXY"], ["JPM", "BAC"],
        ["T", "VZ"], ["WMT", "COST"], ["HD", "LOW"], ["GLD", "IAU"],
        ["QQQ", "VGT"], ["IWM", "VTWO"], ["LUV", "DAL"], ["UNP", "CSX"],
        ["NFLX", "DIS"], ["EBAY", "AMZN"], ["ORCL", "SAP"], ["ADBE", "CRM"],
        ["ABT", "MDT"], ["JNJ", "PFE"], ["CAT", "DE"], ["UPS", "FDX"],
        ["NVDA", "AVGO"], ["NKE", "UAA"], ["MCD", "SBUX"], ["GS", "MS"],
        ["WFC", "C"], ["TGT", "WMT"], ["UNH", "HUM"], ["MDT", "BSX"],
        ["NEE", "DUK"], ["BA", "LMT"], ["MMM", "HON"], ["CMCSA", "CHTR"],
        ["NOW", "WDAY"], ["SPGI", "MCO"], ["LRCX", "AMAT"]
    ]
    
    def default_sidebar(self):
        self.ticker_1 = st.sidebar.text_input(
            "Enter the first ticker symbol",
            value="CAT"
        )
        
        self.ticker_2 = st.sidebar.text_input(
            "Enter the second ticker symbol",
            value="DE"
        )
        
        random_pair = st.sidebar.button("Generate Random Pair")
        
        return random_pair
        
    def create_pair(self):
        return [[self.ticker_1, self.ticker_2]]
    
    def plot_metrics(self, result_dict):
        tickers, pval, vector, z_score, spread, Y = (
        result_dict[k] for k in ["tickers", "pval", "hedge_ratio_vector", "z_score", "spread", "stock_df"]
        )

        st.title("Pair Trading Analysis")
        st.subheader(f"{tickers[0]} & {tickers[1]}")

        # Key statistics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(label="ADF p-value", value=f"{pval:.4f}")
        with col2:
            st.metric(label="Hedge Ratio", value=f"{vector[1]:.4f}")
        with col3:
            st.metric(label="Latest Z-score", value=f"{z_score.iloc[-1]:.2f}")

        # Matplotlib figure
        fig, axs = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
        fig.suptitle(
            f"Pair Analysis: {tickers[0]} & {tickers[1]} | ADF p-value: {pval:.4f}",
            fontsize=14, fontweight="bold"
        )

        # 1) Price series
        axs[0].plot(Y[tickers[0]], label=tickers[0], linewidth=2)
        axs[0].plot(Y[tickers[1]] * abs(vector[1]), label=f"{vector[1]:.2f} × {tickers[1]}", linewidth=2)
        axs[0].set_ylabel("Price")
        axs[0].set_title("Price Series")
        axs[0].legend()

        # 2) Spread
        axs[1].plot(spread, color="darkgreen", linewidth=2)
        axs[1].set_ylabel("Spread")
        axs[1].set_title(f"Spread = {tickers[0]} - {vector[1]:.4f} × {tickers[1]}")

        # 3) Z-score
        axs[2].plot(z_score, color="darkred", linewidth=2)
        axs[2].axhline(1.5, color="gray", linestyle="--", lw=1)
        axs[2].axhline(-1.5, color="gray", linestyle="--", lw=1)
        axs[2].axhline(0, color="black", linestyle="--", lw=1)
        axs[2].set_ylabel("Z-score")
        axs[2].set_title("Z-score of Spread")
        axs[2].set_xlabel("Time")

        plt.tight_layout(rect=[0, 0, 1, 0.96])

        # Show in Streamlit
        st.pyplot(fig)

        # Optionally: Interactive checkboxes for toggling views
        with st.expander("🔍 View raw data"):
            st.write("**Price Data (first 10 rows):**")
            st.dataframe(Y.head(10))
            st.write("**Spread (first 10 rows):**")
            st.dataframe(spread.head(10))
            st.write("**Z-score (first 10 rows):**")
            st.dataframe(z_score.head(10))
    
    def find_random_cointegrated_pair(self):
        candidates = random.sample(self.random_pairs, min(MAX_RANDOM_ATTEMPTS, len(self.random_pairs)))
        with st.spinner("Searching for a cointegrated pair..."):
            for pair in candidates:
                try:
                    return main(pairs=[pair])
                except (NotCointegratedError, ValueError):
                    continue  # not cointegrated / no data for this pair -> try the next one
        st.warning(f"None of {len(candidates)} random pairs was cointegrated. Click 'Generate Random Pair' to try again.")
        return None

    def pairs_trading_default(self):
        random_pair = self.default_sidebar()

        try:
            if random_pair:
                result_dict = self.find_random_cointegrated_pair()
            else:
                result_dict = main(pairs=self.create_pair())
        except NotCointegratedError as e:
            reason = e.skipped.get(f"{self.ticker_1} & {self.ticker_2}", "")
            if reason.startswith("not cointegrated"):
                st.error(f"The pair {self.ticker_1} & {self.ticker_2} is not cointegrated.")
            else:
                st.error(reason or str(e))  # e.g. no price data for a ticker
            st.info("Try different pairs or click random pair generator in the sidebar.")
            return
        except (ValueError, RuntimeError) as e:  # bad ticker / missing API keys / API failure
            st.error(str(e))
            return

        if result_dict is None:
            return

        st.dataframe(result_dict["results"])
        self.plot_metrics(result_dict)
