from main.imports import st, pd, plt, np, sns, datetime
from main.models.bsm import BSMModel
from main.models.msm import MSMModel
from main.utils.create_heatmap import create_heatmap_matrix
from main.utils.calc_time_delta import calc_time_delta
from main.utils.calc_profit import profit_simulation

def get_range_input(param_name: str):
    if param_name == "Volatility (σ)":
        col1, col2 = st.sidebar.columns(2)
        with col1:
            min_val = st.slider(f"{param_name} min", min_value=0.0, value=0.0, help="Minimum volatility value")
        with col2:
            max_val = st.slider(f"{param_name} max", min_value=0.0, value=1.0, help="Maximum volatility value")
        return min_val, max_val
    else:
        col1, col2 = st.sidebar.columns(2)
        with col1:
            min_val = st.number_input(f"{param_name} min", min_value=0.0, value=50.0, help=f"Minimum {param_name} value")
        with col2:
            max_val = st.number_input(f"{param_name} max", min_value=0.0, value=150.0, help=f"Maximum {param_name} value")
        return min_val, max_val

class OptionPricingConfig:
    def __init__(self, S=100, K=100, r=0.05, sigma=0.2, T=1):
        self.model = None
        self.S = S
        self.K = K
        self.r = r
        self.sigma = sigma
        self.T = T
        self.option_types = ["call", "put"]
        self.top_call = None
        self.top_put = None
        self.market_price= None
        self.n_options = None
        self.calc_profit = None
        self.option_type = None
        
    
    def option_pricing_default_sidebar(self):
        st.sidebar.markdown("### Model Parameters")
        sidebar_default = {"S": ("Current asset price", 0.0, 100.0),
                            "K": ("Strike price", 0.0, 100.0),
                            "r": ("Risk-free interest rate", 0.0, 0.05),
                            "sigma": ("Volatility (σ)", 0.0, 0.2)}
        
        for key, (description, min_val, default_val) in sidebar_default.items():
            setattr(self, key, st.sidebar.number_input(
            description,
            min_value=min_val, value=default_val, help=f"Enter {description.lower()}"
        ))
            
        st.sidebar.markdown("---")
        date = st.sidebar.checkbox(
            "Use decimal years for T?",
            help="Check to input time directly in years instead of selecting a date"
        )
        
        if date:
            self.T = st.sidebar.number_input(
                "Time to maturity in years",
                min_value=0.0, value=1.0, help="Enter time to expiration in decimal years"
            )
            
        else:
            strike = st.sidebar.date_input(
                "Select expiration date",
                value=datetime.date.today() + datetime.timedelta(days=30),
                help="Select the option expiration date"
            )
            strike = strike.strftime("%d.%m.%Y")

            delta = calc_time_delta(strike)
            self.T = delta/252
            
        return self.S, self.K, self.r, self.sigma, self.T
        
        
    def option_pricing_default(self):
        st.sidebar.markdown("### Pricing Model")
        model_type = st.sidebar.selectbox(
            "Select pricing model",
            ("Black-Scholes-Merton", "Markov-Switching Multifractal"),
            help="Choose between classical BSM or modern MSM model"
        )
        
        self.option_pricing_default_sidebar()
        st.sidebar.markdown("---")    
        self.calc_profit, self.option_type = self.calc_profit_sidebar_config()
        
        return model_type
    
    def calc_profit_sidebar_config(self):
        st.sidebar.markdown("### Profit Simulation")
        option_type = "call"
        calc_profit = st.sidebar.checkbox(
        "Enable profit calculation",
        help="Calculate expected profit based on market price"
        )
        if calc_profit:
            option_type = st.sidebar.selectbox(
                "Option type",
                self.option_types,
                help="Select call or put option type"
            )
            calc_profit_params = {
                "market_price": ("Market price", 0.0, 10.0),
                "n_options": ("Quantity", 0.0, 1000.0)
            }
            
            for key, (description, min, default) in calc_profit_params.items():
                setattr(self, key, st.sidebar.number_input(
                    description, 
                    min_value=min, value=default,
                    help=f"Enter {description.lower()} for profit calculation"
                ))
                
        return calc_profit, option_type
    
    def profit_calculations(self, type, model):
        profit = {}        
        profit[type] = profit_simulation(option_price=self.market_price, S=self.S, K=self.K, 
                                         r=self.r, sigma=self.sigma, T=self.T, option_type=type, model=model)
        
        avg_profit, roi = profit[type]
        net_profit = avg_profit * self.n_options
        
        profit_df = pd.DataFrame({
        "Net Profit": [f"${net_profit:,.2f}"],
        "Profit/Option": [f"${avg_profit:.4f}"],
        "ROI": [f"{roi:.2f}%"],
        })
        
        st.success(f"### Profit Analysis for {type.upper()} Option")
        st.info(f"**Investment:** ${self.n_options * self.market_price:,.2f} for {self.n_options} options at ${self.market_price} each")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Net Profit", f"${net_profit:,.2f}")
        with col2:
            st.metric("Avg Profit/Option", f"${avg_profit:.4f}")
        with col3:
            st.metric("ROI", "n/a" if np.isnan(roi) else f"{roi:.2f}%")
        
        if model == "bsm":
            st.caption("Calculated from Black-Scholes-Merton model using 1M paths of Geometric Brownian Motion")
            st.latex(r"""
            S_t^{(i)} = S_0 \cdot \exp\left( \sum_{k=1}^{t} \left[ \left( \mu - \frac{1}{2} \sigma^2 \right) \Delta t + \sigma \sqrt{\Delta t} \cdot Z_k^{(i)} \right] \right)
            """)
        elif model == "msm":
            st.caption("Calculated using 100k paths from Markov-Switching Multifractal model")
            st.latex(r"""
            \begin{aligned}
                r_t &= \sigma_t \cdot \varepsilon_t,\quad \varepsilon_t \sim \mathcal{N}(0, 1) \\
                \sigma_t^2 &= \sigma^2 \cdot \prod_{k=1}^{K} M_{k,t} \\
                M_{k,t} &\in \{m_0, m_1\}, \quad \text{with } \mathbb{P}(M_{k,t} = m_1) = \gamma_k \\
                \gamma_k &= 1 - (1 - \gamma_1)^{b^{k - 1}}
            \end{aligned}
            """)
         
    def bsm_config(self):
        self.model = BSMModel(S=self.S, K=self.K, T=self.T, r=self.r, sigma=self.sigma)
        st.header("Black-Scholes-Merton Model")
        st.markdown("### Parameters")
        
        if self.calc_profit:
            self.profit_calculations(type=self.option_type, model="bsm")
        
        params_df = pd.DataFrame({
            "Parameter": ["Spot Price", "Strike Price", "Risk-free Rate", "Volatility", "Time to Maturity"],
            "Value": [f"{self.S:,.2f}", f"{self.K:,.2f}", f"{self.r:.2%}", f"{self.sigma:.2%}", f"{self.T:.2f} years"]
        })
        st.table(params_df)
        
        self.show_option_prices()
        self.heatmap_config()
        
    def msm_config(self):
        self.model = MSMModel(S=self.S, K=self.K, T=self.T, r=self.r, sigma=self.sigma)
        st.header("Markov-Switching Multifractal Model")
        st.markdown("### Parameters")
        
        if self.calc_profit:
            self.profit_calculations(type=self.option_type, model="msm")
        
        params_df = pd.DataFrame({
            "Parameter": ["Spot Price", "Strike Price", "Risk-free Rate", "Volatility", "Time to Maturity"],
            "Value": [f"{self.S:,.2f}", f"{self.K:,.2f}", f"{self.r:.2%}", f"{self.sigma:.2%}", f"{self.T:.2f} years"]
        })
        st.table(params_df)
        
        self.show_option_prices()
               
    def show_option_prices(self):
        price = {}
        for type in self.option_types:
            price[type] = self.model.price_option(option_type=type)
            setattr(self, f"top_{type}", price[type])
            
        st.markdown("### Option Prices")
        callBox, putBox = st.columns(2)

        with callBox:
            st.markdown(
            f"""
            <div style='
                background: linear-gradient(135deg, #4CAF50, #2E7D32);
                padding: 25px;
                border-radius: 16px;
                text-align: center;
                margin: 15px auto;
                transition: transform 0.3s ease;
            ' onmouseover="this.style.transform='scale(1.02)'" 
            onmouseout="this.style.transform='scale(1)'">
                <p style='
                    color: #E8F5E9;
                    font-size: 20px;
                    margin: 0;
                    font-weight: 500;
                '>CALL OPTION</p>
                <h2 style='
                    color: white;
                    font-size: 36px;
                    margin-top: 15px;
                    font-weight: 700;
                    text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
                '>${self.top_call:.3f}</h2>
                <p style='color: #C8E6C9; margin: 5px 0 0 0;'>Theoretical fair value</p>
            </div>
            """,
            unsafe_allow_html=True
        )

        with putBox:
            st.markdown(
            f"""
            <div style='
                background: linear-gradient(135deg, #F44336, #C62828);
                padding: 25px;
                border-radius: 16px;
                text-align: center;
                margin: 15px auto;
                transition: transform 0.3s ease;
            ' onmouseover="this.style.transform='scale(1.02)'" 
            onmouseout="this.style.transform='scale(1)'">
                <p style='
                    color: #FFEBEE;
                    font-size: 20px;
                    margin: 0;
                    font-weight: 500;
                '>PUT OPTION</p>
                <h2 style='
                    color: white;
                    font-size: 36px;
                    margin-top: 15px;
                    font-weight: 700;
                    text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
                '>${self.top_put:.3f}</h2>
                <p style='color: #FFCDD2; margin: 5px 0 0 0;'>Theoretical fair value</p>
            </div>
            """,
            unsafe_allow_html=True
        )
    
    def heatmap_config(self):
        st.sidebar.markdown("---")
        st.sidebar.markdown("### Interactive Heatmap")
        
        try: 
            col1, col2 = st.sidebar.columns(2)
            with col1:
                params_x = st.selectbox(
                    "X-axis parameter",
                    ["Spot Price", "Strike Price", "Volatility (σ)", "Time to Maturity", "Risk-Free Rate"],
                    help="Select parameter for horizontal axis"
                )
            with col2:
                params_y = st.selectbox(
                    "Y-axis parameter",
                    ["Volatility (σ)", "Strike Price", "Spot Price", "Time to Maturity", "Risk-Free Rate"],
                    help="Select parameter for vertical axis"
                )
            
            st.sidebar.markdown("#### Range Settings")
            x_min, x_max = get_range_input(params_x)
            y_min, y_max = get_range_input(params_y)
            
            matrices, x, y = create_heatmap_matrix(self.S, self.K, self.T, self.r, self.sigma, params_x, params_y, x_min, x_max, y_min, y_max)

            st.markdown("### Sensitivity Analysis")
            st.info("Explore how parameter changes affect option prices")
            
            heatmap_call, heatmap_put = st.columns(2)
            
            with heatmap_call:
                fig, ax = plt.subplots(figsize=(10, 8))
                sns.heatmap(matrices[0], 
                            xticklabels=np.round(x, 2), 
                            yticklabels=np.round(y, 2), 
                            cmap="YlOrRd", 
                            annot=True, 
                            fmt=".2f",
                            cbar_kws={'label': 'Option Price ($)'},
                            ax=ax)
                ax.set_xlabel(params_x, fontsize=12)
                ax.set_ylabel(params_y, fontsize=12)
                ax.set_title("CALL Option Heatmap", fontsize=14, fontweight='bold')
                plt.xticks(rotation=45)
                plt.yticks(rotation=0)
                st.pyplot(fig)
            
            with heatmap_put:
                fig, ax = plt.subplots(figsize=(10, 8))
                sns.heatmap(matrices[1], 
                            xticklabels=np.round(x, 2), 
                            yticklabels=np.round(y, 2), 
                            cmap="YlOrRd", 
                            annot=True, 
                            fmt=".2f",
                            cbar_kws={'label': 'Option Price ($)'},
                            ax=ax)
                ax.set_xlabel(params_x, fontsize=12)
                ax.set_ylabel(params_y, fontsize=12)
                ax.set_title("PUT Option Heatmap", fontsize=14, fontweight='bold')
                plt.xticks(rotation=45)
                plt.yticks(rotation=0)
                st.pyplot(fig)
        except:
            st.error("Please select two distinct parameters for the heatmap")