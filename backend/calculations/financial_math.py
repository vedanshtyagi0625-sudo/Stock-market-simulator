"""
Core Financial & Portfolio Mathematics Engine.
Implements exact valuation, profit/loss, return percentage, weighted-average cost,
risk volatility, drawdown, and diversification formulas.
"""

import math
from typing import Any


def calculate_holding_value(quantity: int | float, current_price: float) -> float:
    """Holding Value = Quantity × Current Price"""
    return round(float(quantity) * float(current_price), 2)


def calculate_invested_value(quantity: int | float, average_purchase_price: float) -> float:
    """Invested Value = Quantity × Average Purchase Price"""
    return round(float(quantity) * float(average_purchase_price), 2)


def calculate_profit_loss(current_value: float, invested_value: float) -> float:
    """Profit/Loss = Current Value − Invested Value"""
    return round(float(current_value) - float(invested_value), 2)


def calculate_return_percentage(profit_loss: float, invested_value: float) -> float:
    """Return Percentage = (Profit/Loss ÷ Invested Value) × 100"""
    if float(invested_value) <= 0:
        return 0.0
    return round((float(profit_loss) / float(invested_value)) * 100.0, 2)


def calculate_portfolio_value(available_cash: float, total_holding_value: float) -> float:
    """Portfolio Value = Available Cash + Total Holding Value"""
    return round(float(available_cash) + float(total_holding_value), 2)


def calculate_new_average_price(
    old_quantity: int, old_avg_price: float, buy_quantity: int, buy_price: float
) -> float:
    """
    Weighted Average Purchase Price when adding to an existing holding:
    New Avg = ((Old Qty × Old Avg) + (Buy Qty × Buy Price)) / (Old Qty + Buy Qty)
    """
    total_qty = int(old_quantity) + int(buy_quantity)
    if total_qty <= 0:
        return 0.0
    total_cost = (float(old_quantity) * float(old_avg_price)) + (
        float(buy_quantity) * float(buy_price)
    )
    return round(total_cost / total_qty, 2)


def calculate_realized_pnl(sell_quantity: int, sell_price: float, average_price: float) -> float:
    """Realized Profit/Loss on selling shares = (Sell Price - Average Purchase Price) × Quantity"""
    return round((float(sell_price) - float(average_price)) * int(sell_quantity), 2)


def enrich_holding_metrics(holding_row: dict[str, Any]) -> dict[str, Any]:
    """
    Compute complete financial metrics for a single holding joined with current stock data.
    """
    qty = int(holding_row["quantity"])
    avg_price = float(holding_row["average_price"])
    curr_price = float(holding_row["current_price"])
    prev_price = float(holding_row.get("previous_price", curr_price))

    invested_val = calculate_invested_value(qty, avg_price)
    holding_val = calculate_holding_value(qty, curr_price)
    pnl = calculate_profit_loss(holding_val, invested_val)
    return_pct = calculate_return_percentage(pnl, invested_val)

    day_price_change = round(curr_price - prev_price, 2)
    day_price_change_pct = (
        round((day_price_change / prev_price) * 100.0, 2) if prev_price > 0 else 0.0
    )
    day_holding_pnl = round(day_price_change * qty, 2)

    return {
        "id": holding_row.get("id"),
        "portfolio_id": holding_row.get("portfolio_id"),
        "stock_id": holding_row.get("stock_id"),
        "symbol": holding_row["symbol"],
        "company_name": holding_row.get("company_name", holding_row["symbol"]),
        "sector": holding_row.get("sector", "General"),
        "quantity": qty,
        "average_price": round(avg_price, 2),
        "current_price": round(curr_price, 2),
        "previous_price": round(prev_price, 2),
        "invested_value": invested_val,
        "holding_value": holding_val,
        "current_value": holding_val,
        "profit_loss": pnl,
        "return_percentage": return_pct,
        "day_change": day_price_change,
        "day_change_pct": day_price_change_pct,
        "day_pnl": day_holding_pnl,
        "beta": float(holding_row.get("beta", 1.0)),
        "pe_ratio": float(holding_row.get("pe_ratio", 0.0)),
    }


def compute_portfolio_summary(
    portfolio_row: dict[str, Any], enriched_holdings: list[dict[str, Any]]
) -> dict[str, Any]:
    """
    Aggregate all holding metrics and available cash into a complete portfolio valuation summary.
    Strictly uses database-derived values and required financial formulas.
    """
    initial_cash = round(float(portfolio_row.get("initial_cash", 100000.0)), 2)
    available_cash = round(float(portfolio_row.get("available_cash", 0.0)), 2)
    realized_pnl = round(float(portfolio_row.get("realized_pnl", 0.0)), 2)

    total_invested = round(sum(h["invested_value"] for h in enriched_holdings), 2)
    total_holding_value = round(sum(h["holding_value"] for h in enriched_holdings), 2)
    total_profit_loss = calculate_profit_loss(total_holding_value, total_invested)
    overall_return_pct = calculate_return_percentage(total_profit_loss, total_invested)
    total_portfolio_value = calculate_portfolio_value(available_cash, total_holding_value)

    daily_pnl = round(sum(h["day_pnl"] for h in enriched_holdings), 2)
    previous_holding_value = round(total_holding_value - daily_pnl, 2)
    daily_return_pct = (
        round((daily_pnl / previous_holding_value) * 100.0, 2)
        if previous_holding_value > 0
        else 0.0
    )

    total_account_gain = round(total_portfolio_value - initial_cash, 2)
    total_account_return_pct = (
        round((total_account_gain / initial_cash) * 100.0, 2) if initial_cash > 0 else 0.0
    )

    # Calculate portfolio allocation weights
    for h in enriched_holdings:
        h["weight_in_holdings_pct"] = (
            round((h["holding_value"] / total_holding_value) * 100.0, 2)
            if total_holding_value > 0
            else 0.0
        )
        h["weight_in_portfolio_pct"] = (
            round((h["holding_value"] / total_portfolio_value) * 100.0, 2)
            if total_portfolio_value > 0
            else 0.0
        )

    # Identify best and worst performing stocks by return_percentage
    best_stock = None
    worst_stock = None
    if enriched_holdings:
        sorted_by_ret = sorted(
            enriched_holdings,
            key=lambda x: (x["return_percentage"], x["profit_loss"]),
            reverse=True,
        )
        best_stock = sorted_by_ret[0]
        worst_stock = sorted_by_ret[-1]

    return {
        "portfolio_id": portfolio_row["id"],
        "portfolio_name": portfolio_row.get("name", "Primary Virtual Equity Portfolio"),
        "currency": portfolio_row.get("currency", "INR"),
        "currency_symbol": "₹",
        "initial_cash": initial_cash,
        "available_cash": available_cash,
        "total_invested": total_invested,
        "total_holding_value": total_holding_value,
        "total_portfolio_value": total_portfolio_value,
        "total_profit_loss": total_profit_loss,
        "overall_return_pct": overall_return_pct,
        "realized_pnl": realized_pnl,
        "total_account_gain": total_account_gain,
        "total_account_return_pct": total_account_return_pct,
        "daily_pnl": daily_pnl,
        "daily_return_pct": daily_return_pct,
        "stocks_held_count": len(enriched_holdings),
        "total_shares_count": sum(h["quantity"] for h in enriched_holdings),
        "cash_allocation_pct": (
            round((available_cash / total_portfolio_value) * 100.0, 2)
            if total_portfolio_value > 0
            else 100.0
        ),
        "equity_allocation_pct": (
            round((total_holding_value / total_portfolio_value) * 100.0, 2)
            if total_portfolio_value > 0
            else 0.0
        ),
        "best_performing_stock": best_stock,
        "worst_performing_stock": worst_stock,
    }


def compute_series_risk_metrics(closes: list[float]) -> dict[str, Any]:
    """
    Calculate historical return, annualized volatility, maximum drawdown,
    and risk tier from a chronological list of daily closing prices.
    """
    if not closes or len(closes) < 2:
        return {
            "period_return_pct": 0.0,
            "annualized_volatility_pct": 0.0,
            "max_drawdown_pct": 0.0,
            "sharpe_proxy": 0.0,
            "risk_level": "Low",
        }

    daily_returns = []
    for i in range(1, len(closes)):
        if closes[i - 1] > 0:
            daily_returns.append((closes[i] - closes[i - 1]) / closes[i - 1])

    if not daily_returns:
        return {
            "period_return_pct": 0.0,
            "annualized_volatility_pct": 0.0,
            "max_drawdown_pct": 0.0,
            "sharpe_proxy": 0.0,
            "risk_level": "Low",
        }

    mean_ret = sum(daily_returns) / len(daily_returns)
    variance = sum((r - mean_ret) ** 2 for r in daily_returns) / max(1, len(daily_returns) - 1)
    daily_std = math.sqrt(variance)
    annualized_vol_pct = round(daily_std * math.sqrt(252) * 100.0, 2)

    # Max drawdown calculation
    peak = closes[0]
    max_dd = 0.0
    for c in closes:
        if c > peak:
            peak = c
        dd = ((c - peak) / peak) * 100.0 if peak > 0 else 0.0
        if dd < max_dd:
            max_dd = dd

    period_ret_pct = round(((closes[-1] - closes[0]) / closes[0]) * 100.0, 2)
    annualized_ret_pct = mean_ret * 252 * 100.0
    risk_free_rate = 6.5  # Representative India 10Y benchmark % for Sharpe proxy
    sharpe = (
        round((annualized_ret_pct - risk_free_rate) / annualized_vol_pct, 2)
        if annualized_vol_pct > 0
        else 0.0
    )

    if annualized_vol_pct >= 24.0 or abs(max_dd) >= 15.0:
        risk_level = "High"
    elif annualized_vol_pct >= 16.0 or abs(max_dd) >= 8.0:
        risk_level = "Moderate"
    else:
        risk_level = "Conservative"

    return {
        "period_return_pct": period_ret_pct,
        "annualized_volatility_pct": annualized_vol_pct,
        "max_drawdown_pct": round(max_dd, 2),
        "sharpe_proxy": sharpe,
        "risk_level": risk_level,
    }


def compute_diversification_metrics(enriched_holdings: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Compute sector weights and a 0-100 Portfolio Diversification Score based on
    holding count, sector spread, and Herfindahl-Hirschman concentration index.
    """
    if not enriched_holdings:
        return {
            "score": 0,
            "rating": "No Active Holdings",
            "sector_count": 0,
            "holding_count": 0,
            "top_sector": None,
            "top_sector_weight_pct": 0.0,
            "explanation": "Portfolio currently holds 100% virtual cash with zero equity exposure.",
        }

    total_val = sum(h["holding_value"] for h in enriched_holdings)
    if total_val <= 0:
        return {
            "score": 0,
            "rating": "Unallocated",
            "sector_count": 0,
            "holding_count": 0,
            "top_sector": None,
            "top_sector_weight_pct": 0.0,
            "explanation": "No active market value in holdings.",
        }

    sector_map: dict[str, float] = {}
    hhi_stocks = 0.0
    for h in enriched_holdings:
        w = h["holding_value"] / total_val
        hhi_stocks += w * w
        sec = h.get("sector", "General")
        sector_map[sec] = sector_map.get(sec, 0.0) + h["holding_value"]

    sector_weights = sorted(
        [
            {"sector": s, "value": round(v, 2), "weight_pct": round((v / total_val) * 100.0, 2)}
            for s, v in sector_map.items()
        ],
        key=lambda x: x["weight_pct"],
        reverse=True,
    )

    n_stocks = len(enriched_holdings)
    n_sectors = len(sector_weights)
    top_sec = sector_weights[0]

    # Score combines stock spread (up to 45 pts), sector diversity (up to 35 pts), and low concentration (up to 20 pts)
    stock_pts = min(45.0, n_stocks * 7.5)
    sector_pts = min(35.0, n_sectors * 8.75)
    conc_pts = max(0.0, (1.0 - hhi_stocks) * 25.0)
    score = int(round(min(100.0, stock_pts + sector_pts + conc_pts)))

    if score >= 75:
        rating = "Well Diversified"
    elif score >= 50:
        rating = "Moderately Diversified"
    else:
        rating = "Concentrated Exposure"

    explanation = (
        f"Spread across {n_stocks} stock(s) and {n_sectors} market sector(s). "
        f"Largest sector exposure is {top_sec['sector']} at {top_sec['weight_pct']}% of equity value."
    )

    return {
        "score": score,
        "rating": rating,
        "sector_count": n_sectors,
        "holding_count": n_stocks,
        "top_sector": top_sec["sector"],
        "top_sector_weight_pct": top_sec["weight_pct"],
        "sector_breakdown": sector_weights,
        "explanation": explanation,
    }
