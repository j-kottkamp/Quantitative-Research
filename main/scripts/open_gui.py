import os
import sys

# Allow "cd main && streamlit run scripts/open_gui.py": put the project root on sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from main.gui.option_pricing_module import OptionPricingConfig
from main.gui.option_analysis_module import OptionAnalysisConfig
from main.gui.gbm_generator_module import GBMGeneratorConfig
from main.gui.stock_data_module import StockDataConfig
from main.gui.pairs_trading_module import PairsTradingConfig
from main.gui.main_config import main_config_page



def main():
    application = main_config_page()
    if application == "Option Pricing Module":
        module = OptionPricingConfig()
        model_type = module.option_pricing_default()
        if model_type == "Black-Scholes-Merton":
            module.bsm_config()
        elif model_type == "Markov-Switching Multifractal":
            module.msm_config()
    elif application == "Option Data Analysis":
        module = OptionAnalysisConfig()
        module.option_analysis_default()
    elif application == "GBM Generator":
        module = GBMGeneratorConfig()
        module.gbm_generator_default()
    elif application == "Stock Data Analysis":
        module = StockDataConfig()
        module.stock_data_default()
    elif application == "Pairs Trading":
        module = PairsTradingConfig()
        module.pairs_trading_default()

if __name__ == "__main__":
    main()