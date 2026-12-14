from main.imports import np
from main.models.msm import MSMModel

def profit_simulation(option_price=10, S=100, K=100, r=0.05, sigma=0.2, T=1, option_type="call", model="msm"):
    '''
    Expected profit of buying one option at "option_price" under the chosen model.
    - model: "bsm" (1M GBM paths) or "msm" (100k MSM paths)
    Returns (avg_profit, roi in %). roi is nan if option_price is 0.
    '''
    if option_type not in ("call", "put"):
        raise ValueError(f"option_type must be 'call' or 'put'. Currently {option_type}")

    T = max(T, 0)

    if model == "bsm":
        # Only the terminal price matters, and GBM has a closed form for it:
        # S_T = S0 * exp((r - sigma^2/2) T + sigma sqrt(T) Z). Simulating every daily step
        # for 1M paths would need several GB of RAM for the same result.
        n = 1000000
        Z = np.random.standard_normal(n)
        price_at_maturity = S * np.exp((r - 0.5 * sigma**2) * T + sigma * np.sqrt(T) * Z)

    elif model == "msm":
        msm = MSMModel(S=S, K=K, T=T, r=r, sigma=sigma)
        price_at_maturity = msm.monte_carlo_simulate()

    else:
        raise ValueError(f"model must be 'bsm' or 'msm'. Currently {model}")

    if option_type == "call":
        payoff = np.maximum(price_at_maturity - K, 0)
    else:
        payoff = np.maximum(K - price_at_maturity, 0)

    discounted_payoff = payoff * np.exp(-r * T)

    profit = discounted_payoff - option_price
    avg_profit = np.mean(profit)
    roi = (avg_profit / option_price) * 100 if option_price > 0 else np.nan

    return avg_profit, roi

if __name__ == "__main__":
    avg_profit, roi = profit_simulation()
    print(f"Avg Profit: {avg_profit.round(4)}\nReturn on investment: {roi.round(2)}%")
