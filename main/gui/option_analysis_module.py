from main.imports import st, np, plt, sns, pd
from main.utils.live_option_data import OptionData
from main.models.msm import MSMModel
from main.models.bsm import BSMModel
from main.utils.live_stock_data import get_stock_data

class OptionAnalysisConfig:
    def __init__(self):
        self.option_type = "call"
        self.ticker = "AAPL"
        self.model = "Black-Scholes-Merton"
        self.chain = None
        
        data = {"ticker": "AAPL",
                "tf": "1Day",
                "limit": "365",
                "adj": "raw",
                "feed": "sip",
                "sort": "asc",
                "start": None,
                "end": "2030-05-30",
                "live": True}
        
        self.prices = get_stock_data(data)
                       
    def option_analysis_default(self):
        st.sidebar.markdown("### Option Analysis Configuration")
        self.option_type = st.sidebar.selectbox(
            "Option Type",
            ("call", "put")
        )
        self.ticker = st.sidebar.text_input(
            "Ticker Symbol",
            value="AAPL"
        )
        
        st.sidebar.markdown("---")
        select_data = st.sidebar.checkbox(
            "Show Selected Data"
        )
        
        try:
            self.chain = OptionData(ticker=self.ticker, option_type=self.option_type)
        except:
            st.error("Please enter a valid ticker symbol (e.g., AAPL, TSLA, MSFT)")
        
        if select_data:
            st.sidebar.markdown("### Data Filtering")
            data_type = st.sidebar.selectbox(
                "Select Data Column",
                ('strike', 'expiration', 'currency', 'lastPrice', 'change',
                'percentChange', 'volume', 'openInterest', 'bid', 'ask', 'contractSize',
                'lastTradeDate', 'impliedVolatility', 'inTheMoney', 'timeToMaturity', 'moneyness')
            )

            option_data = self.chain.get_option_data(data=data_type)
            
        else:
            option_data = self.chain.return_full_data()
            
        st.sidebar.markdown("---")
        compare = st.sidebar.checkbox(
            "Model Comparison Analysis"
        )
        
        if compare:
            self.compare_default()
            
        else:
            matrix = st.sidebar.checkbox(
                "Create Custom Matrix View"
            )
            
            if matrix:
                self.create_matrix()
                
            else:
                st.header(f"{self.ticker} {self.option_type.upper()} Options")
                
                if option_data is not None and not option_data.empty:
                    st.info("For optimal viewing, hover over the data table and select 'Fullscreen' or use the column resize handles")
                    if not select_data:
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Total Options", len(option_data))
                        with col2:
                            if 'volume' in option_data.columns:
                                st.metric("Total Volume", option_data['volume'].sum())
                        with col3:
                            if 'openInterest' in option_data.columns:
                                st.metric("Total Open Interest", option_data['openInterest'].sum())
                    
                else:
                    st.warning("No option data available for the selected ticker")
            
    def compare_sidebar(self):
        st.sidebar.markdown("### Option Filter Criteria")
        st.sidebar.info("Keep Ranges Small")
        
        last_price = self.prices["close"].iloc[-1]

        ttm = st.sidebar.slider(
            "Time to Maturity Range (years)",
            min_value=0.0,
            max_value=2.0,
            value=(0.25, 1.0),
            help="Filter options by time to expiration"
        )
        
        strike = st.sidebar.slider(
            "Strike Price Range",
            min_value=float(last_price * 0.5),
            max_value=float(last_price * 2),
            value=(float(last_price * 0.8), float(last_price * 1.2)),
            help="Filter options by strike price range"
            )
        
        return ttm, strike
            
    def compare_default(self):
        ttm, strike = self.compare_sidebar()
        df = self.option_model_comparison(ttm, strike)
        
        st.header("Model Comparison Analysis")
        st.subheader(f"Comparing {self.ticker} {self.option_type.upper()} Options")
        
        market_diffs = {
            "MSM Market Differences": df["msm_market_diff"],
            "Fair MSM Market Differences": df["fair_msm_market_diff"],
            "BSM Market Differences": df["bsm_market_diff"],
            "Fair BSM Market Differences": df["fair_bsm_market_diff"],
        }

        other_diffs = {
            "Model Differences": df["model_diff"],
            "Fair Model Differences": df["fair_model_diff"],
            "MSM vs Fair MSM Differences": df["msm_fair_msm_diff"],
            "BSM vs Fair BSM Differences": df["bsm_fair_bsm_diff"],
            "Estimated vs Implied Volatility Differences": df["est_imp_vol_diff"],
        }
        
        st.markdown("#### Price Difference Visualization")
        market_plot, other_plot = st.columns(2)
        
        with market_plot:
            fig, ax = plt.subplots(figsize=(14, 6))
            for label, data in market_diffs.items():
                ax.plot(range(len(data)), data.values, label=label, linewidth=2)
            
            ax.set_title("Market Price Differences", fontsize=14, fontweight='bold')
            ax.set_xlabel("Option Index")
            ax.set_ylabel("Price Difference ($)")
            ax.legend(loc='upper right', fontsize="small")
            ax.grid(True, alpha=0.3)
            
            st.pyplot(fig)
            
        with other_plot:
            fig, ax = plt.subplots(figsize=(14, 6))
            for label, data in other_diffs.items():
                ax.plot(range(len(data)), data.values, label=label, linewidth=2)
            
            ax.set_title("Model Comparison Differences", fontsize=14, fontweight='bold')
            ax.set_xlabel("Option Index")
            ax.set_ylabel("Difference Value")
            ax.legend(loc='upper right', fontsize="small")
            ax.grid(True, alpha=0.3)
            
            st.pyplot(fig)
            
        st.markdown("#### Summary Statistics")
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("##### Market Differences Summary")
            market_stats = pd.DataFrame({
                "Statistic": ["Mean", "Median", "Std Dev", "Min", "Max"],
                "MSM-Market": [
                    f"${df['msm_market_diff'].mean():.3f}",
                    f"${df['msm_market_diff'].median():.3f}",
                    f"${df['msm_market_diff'].std():.3f}",
                    f"${df['msm_market_diff'].min():.3f}",
                    f"${df['msm_market_diff'].max():.3f}"
                ],
                "BSM-Market": [
                    f"${df['bsm_market_diff'].mean():.3f}",
                    f"${df['bsm_market_diff'].median():.3f}",
                    f"${df['bsm_market_diff'].std():.3f}",
                    f"${df['bsm_market_diff'].min():.3f}",
                    f"${df['bsm_market_diff'].max():.3f}"
                ]
            })
            st.table(market_stats.style)
            
        with col2:
            st.markdown("##### Volatility Comparison")
            vol_stats = pd.DataFrame({
                "Volatility Type": ["Estimated", "Implied", "Difference"],
                "Value": [
                    f"{df['est_imp_vol_diff'].mean() + df['impliedVolatility'].mean():.3f}",
                    f"{df['impliedVolatility'].mean():.3f}",
                    f"{df['est_imp_vol_diff'].mean():.3f}"
                ]
            })
            st.table(vol_stats)
            
        st.markdown("#### Detailed Comparison Data")
        st.dataframe(df.style.format({
            'K': '{:.2f}',
            'T': '{:.3f}',
            'option_price': '{:.3f}',
            'msm_price': '{:.3f}',
            'fair_msm_price': '{:.3f}',
            'bsm_price': '{:.3f}',
            'fair_bsm_price': '{:.3f}',
            'model_diff': '{:.3f}',
            'fair_model_diff': '{:.3f}',
            'msm_market_diff': '{:.3f}',
            'fair_msm_market_diff': '{:.3f}',
            'bsm_market_diff': '{:.3f}',
            'fair_bsm_market_diff': '{:.3f}',
            'msm_fair_msm_diff': '{:.3f}',
            'bsm_fair_bsm_diff': '{:.3f}',
            'est_imp_vol_diff': '{:.3f}'
        }), use_container_width=True)
            
    def option_model_comparison(self, ttm, strike):
        log_returns = np.log(self.prices["close"] / self.prices["close"].shift(1)).dropna()
        sigma_est = log_returns.std() * np.sqrt(252)
        spot_price = self.prices["close"].iloc[-1]
        
        option_chain_df = self.chain.return_full_data()
        
        min_ttm, max_ttm = ttm[0], ttm[1]
        min_strike, max_strike = strike[0], strike[1]
       
        filtered_df = option_chain_df[
            (option_chain_df["timeToMaturity"] > min_ttm) &
            (option_chain_df["timeToMaturity"] < max_ttm) &
            (option_chain_df["strike"] > min_strike) &
            (option_chain_df["strike"] < max_strike)
        ][["strike", "timeToMaturity", "impliedVolatility", "bid", "ask"]].drop_duplicates()

        option_pairs = filtered_df.values
        
        df = pd.DataFrame(columns=["K", "T", "impliedVolatility", "option_price", "msm_price", "fair_msm_price", "bsm_price", "fair_bsm_price", "model_diff", "fair_model_diff", 
                                   "msm_market_diff", "fair_msm_market_diff", "bsm_market_diff", "fair_bsm_market_diff", "msm_fair_msm_diff", 
                                   "bsm_fair_bsm_diff", "est_imp_vol_diff"])
                    
        i = 0
        end = 10
        for K, T, imp_vol, bid, ask in option_pairs:
            i += 1
            if i % end == 0:
                break
            
            model_msm = MSMModel(sigma=sigma_est, S=spot_price, r=0.0425, dt=1/252, K=K, T=T)
            model_fair_msm = MSMModel(sigma=imp_vol, S=spot_price, r=0.0425, dt=1/252, K=K, T=T)
            model_bsm = BSMModel(sigma=sigma_est, S=spot_price, r=0.0425, K=K, T=T,)
            model_fair_bsm = BSMModel(sigma=imp_vol, S=spot_price, r=0.0425, K=K, T=T,)
            
            msm_price = model_msm.price_option(option_type=self.option_type, n_sims=50000)
            fair_msm_price = model_fair_msm.price_option(option_type=self.option_type, n_sims=50000)
            bsm_price = model_bsm.price_option(option_type=self.option_type)
            fair_bsm_price = model_fair_bsm.price_option(option_type=self.option_type)
            market_price = (bid + ask) / 2

            new_row = {
                "K": K,                   
                "T": T,
                "impliedVolatility": imp_vol,
                "option_price": market_price,            
                "msm_price": msm_price,        
                "fair_msm_price": fair_msm_price,    
                "bsm_price": bsm_price,        
                "fair_bsm_price": fair_bsm_price,    
                "model_diff": msm_price - bsm_price,        
                "fair_model_diff": fair_msm_price - fair_bsm_price,  
                "msm_market_diff": msm_price - market_price,    
                "fair_msm_market_diff": fair_msm_price - market_price,
                "bsm_market_diff": bsm_price - market_price,
                "fair_bsm_market_diff": fair_bsm_price - market_price,
                "msm_fair_msm_diff": msm_price - fair_msm_price,
                "bsm_fair_bsm_diff": bsm_price - fair_bsm_price,
                "est_imp_vol_diff": sigma_est - imp_vol
            }
            
            df = pd.concat([df, pd.DataFrame([new_row])])

        return df
    
    def create_matrix(self):
        st.sidebar.markdown("### Matrix Configuration")
        params = ["expiration", "strike", "impliedVolatility", "timeToMaturity", "moneyness", "lastPrice", "bid", "ask", "volume", 
            "percentChange", "change", "openInterest", "currency", "contractSize", "lastTradeDate", "inTheMoney"]
        
        params_x = st.sidebar.selectbox(
            "X-Axis Parameter",
            params,
            help="Select parameter for the matrix rows"
        )
        params_y = st.sidebar.selectbox(
            "Y-Axis Parameter",
            [p for p in params if p != params_x],
            help="Select parameter for the matrix columns"
        )
        params_val = st.sidebar.selectbox(
            "Value Parameter",
            [p for p in params if p != params_x and p != params_y],
            help="Select parameter to display as values"
        )
        
        matrix_params = [params_x, params_y, params_val]
        
        matrix = self.chain.create_option_matrix(matrix_params=matrix_params)
        
        st.header("Option Matrix View")
        st.subheader(f"{params_x} x {params_y} with {params_val} values")
        
        fig, ax = plt.subplots(figsize=(12, 8))
        sns.heatmap(matrix, annot=True, fmt=".2f", cmap="YlOrRd", ax=ax)
        ax.set_title(f"Option {params_val} by {params_x} and {params_y}")
        st.pyplot(fig)
        
        st.dataframe(matrix.style.background_gradient(cmap="YlOrRd"), use_container_width=True)