"""
Investment Scenario Comparison & Historical Backtest Engine.
Evaluates hypothetical capital allocations across single stocks, equal-weight baskets,
and custom percentage allocations using historical SQLite price series.
"""

import json
from typing import Any
from database.db import get_db_connection, transaction_context, DATA_SOURCE_LABEL
from backend.calculations.financial_math import (
    calculate_profit_loss,
    calculate_return_percentage,
    compute_series_risk_metrics,
)
from backend.services.portfolio_service import PortfolioValidationError

SCENARIO_DISCLAIMER = (
    "HYPOTHETICAL SIMULATION & HISTORICAL BACKTEST ONLY: Scenario outcomes are calculated "
    "from historical sample price series for educational analysis. They do not represent "
    "financial advice and do not guarantee or promise future market returns."
)


def evaluate_scenario(
    payload: dict[str, Any],
    portfolio_id: int = 1,
    save_to_db: bool = False,
) -> dict[str, Any]:
    """
    Evaluate a hypothetical investment scenario across one or more stocks.
    Supports three allocation modes:
    - 'custom_amounts': Each item specifies {'symbol': 'TCS', 'amount': 10000}
    - 'equal_split': 'total_investment' split equally across selected symbols
    - 'percentage_weights': 'total_investment' allocated by 'weight_pct' per symbol
    """
    scenario_name = str(payload.get("name") or "Hypothetical Scenario Comparison").strip()
    mode = str(payload.get("mode") or "custom_amounts").strip().lower()
    horizon_days = int(payload.get("horizon_days") or 90)
    horizon_days = max(10, min(horizon_days, 180))

    raw_items = payload.get("allocations") or payload.get("items") or []
    if not isinstance(raw_items, list) or len(raw_items) == 0:
        raise PortfolioValidationError(
            "Please provide at least one stock allocation to compare.", "EMPTY_SCENARIO"
        )

    if len(raw_items) > 12:
        raise PortfolioValidationError(
            "A scenario comparison can include at most 12 stocks at once.", "TOO_MANY_ITEMS"
        )

    # Normalize allocations into [{'symbol': SYM, 'amount': FLOAT, 'weight_pct': FLOAT}]
    normalized: list[dict[str, Any]] = []

    if mode == "equal_split":
        total_inv = float(payload.get("total_investment") or 30000.0)
        if total_inv < 100 or total_inv > 100_000_000:
            raise PortfolioValidationError(
                "Total investment must be between ₹100 and ₹10,00,00,000.", "INVALID_AMOUNT"
            )
        per_stock = round(total_inv / len(raw_items), 2)
        for item in raw_items:
            sym = (item.get("symbol") if isinstance(item, dict) else str(item)).strip().upper()
            normalized.append({"symbol": sym, "amount": per_stock})

    elif mode == "percentage_weights":
        total_inv = float(payload.get("total_investment") or 50000.0)
        if total_inv < 100 or total_inv > 100_000_000:
            raise PortfolioValidationError(
                "Total investment must be between ₹100 and ₹10,00,00,000.", "INVALID_AMOUNT"
            )
        weights_sum = 0.0
        for item in raw_items:
            sym = str(item.get("symbol", "")).strip().upper()
            w = float(item.get("weight_pct") or item.get("weight") or 0.0)
            if w <= 0:
                raise PortfolioValidationError(
                    f"Allocation percentage for {sym or 'stock'} must be greater than 0%.",
                    "INVALID_WEIGHT",
                )
            weights_sum += w
            normalized.append({"symbol": sym, "amount": round(total_inv * (w / 100.0), 2), "weight_pct": w})

        if abs(weights_sum - 100.0) > 0.5:
            raise PortfolioValidationError(
                f"Allocation percentages must sum to 100% (currently {weights_sum:.1f}%).",
                "WEIGHT_SUM_MISMATCH",
            )
    else:
        # custom_amounts (e.g. Invest ₹10,000 in Stock A, ₹20,000 in Stock B)
        for item in raw_items:
            sym = str(item.get("symbol", "")).strip().upper()
            try:
                amt = round(float(item.get("amount") or 0.0), 2)
            except (ValueError, TypeError):
                raise PortfolioValidationError(f"Invalid investment amount for {sym}.", "INVALID_AMOUNT")
            if amt < 100 or amt > 100_000_000:
                raise PortfolioValidationError(
                    f"Investment amount for {sym} must be between ₹100 and ₹10,00,00,000.",
                    "INVALID_AMOUNT",
                )
            normalized.append({"symbol": sym, "amount": amt})

    total_initial = round(sum(x["amount"] for x in normalized), 2)
    for x in normalized:
        x["weight_pct"] = round((x["amount"] / total_initial) * 100.0, 2) if total_initial > 0 else 0.0

    conn = get_db_connection()
    try:
        leg_results = []
        common_dates: list[str] = []

        for item in normalized:
            sym = item["symbol"]
            amount = item["amount"]

            stock_row = conn.execute(
                "SELECT * FROM stocks WHERE UPPER(symbol) = ?;", (sym,)
            ).fetchone()
            if not stock_row:
                raise PortfolioValidationError(
                    f"Stock '{sym}' not found in simulator database.", "STOCK_NOT_FOUND", 404
                )

            hist_rows = conn.execute(
                """
                SELECT price_date, close_price
                FROM stock_price_history
                WHERE UPPER(symbol) = ?
                ORDER BY price_date DESC
                LIMIT ?;
                """,
                (sym, horizon_days),
            ).fetchall()

            series = list(reversed(hist_rows))
            if not series:
                start_px = float(stock_row["previous_price"])
                end_px = float(stock_row["current_price"])
                dates = ["Start", "Current"]
                closes = [start_px, end_px]
            else:
                dates = [r["price_date"] for r in series]
                closes = [float(r["close_price"]) for r in series]
                start_px = closes[0]
                end_px = closes[-1]

            if not common_dates or len(dates) < len(common_dates):
                common_dates = dates

            units = amount / start_px if start_px > 0 else 0.0
            final_val = round(units * end_px, 2)
            pnl = calculate_profit_loss(final_val, amount)
            ret_pct = calculate_return_percentage(pnl, amount)
            risk = compute_series_risk_metrics(closes)

            beta = round(float(stock_row["beta"] or 1.0), 2)
            risk_explanation = (
                f"{sym} ({stock_row['sector']}) exhibited {risk['annualized_volatility_pct']}% annualized "
                f"historical volatility with a maximum drawdown of {risk['max_drawdown_pct']}% over the "
                f"{len(closes)}-day window (Beta: {beta}). Risk classification: {risk['risk_level']}."
            )

            daily_values = [round(units * c, 2) for c in closes]

            leg_results.append(
                {
                    "symbol": sym,
                    "company_name": stock_row["company_name"],
                    "sector": stock_row["sector"],
                    "weight_pct": item["weight_pct"],
                    "initial_investment": amount,
                    "start_price": round(start_px, 2),
                    "end_price": round(end_px, 2),
                    "hypothetical_units": round(units, 4),
                    "hypothetical_final_value": final_val,
                    "profit_loss": pnl,
                    "return_percentage": ret_pct,
                    "beta": beta,
                    "risk_metrics": risk,
                    "risk_explanation": risk_explanation,
                    "dates": dates,
                    "value_series": daily_values,
                }
            )

        # Combined scenario summary
        combined_final_value = round(sum(l["hypothetical_final_value"] for l in leg_results), 2)
        combined_pnl = calculate_profit_loss(combined_final_value, total_initial)
        combined_return_pct = calculate_return_percentage(combined_pnl, total_initial)

        # Build aligned combined timeline curve & equal-weight benchmark curve for comparison
        n_points = len(common_dates)
        combined_curve = []
        equal_benchmark_curve = []

        equal_per_leg = total_initial / len(leg_results) if leg_results else 0.0

        for idx in range(n_points):
            dt = common_dates[idx]
            comb_v = 0.0
            eq_v = 0.0
            for leg in leg_results:
                offset = len(leg["value_series"]) - n_points + idx
                leg_v = leg["value_series"][max(0, offset)]
                comb_v += leg_v
                # Equal-weight benchmark value at this date
                start_p = leg["start_price"]
                cur_p = (leg_v / leg["initial_investment"]) * start_p if leg["initial_investment"] > 0 else start_p
                eq_v += (equal_per_leg / start_p) * cur_p if start_p > 0 else equal_per_leg

            combined_curve.append({"date": dt, "value": round(comb_v, 2)})
            equal_benchmark_curve.append({"date": dt, "value": round(eq_v, 2)})

        combined_closes = [pt["value"] for pt in combined_curve]
        combined_risk = compute_series_risk_metrics(combined_closes)

        best_leg = max(leg_results, key=lambda x: x["return_percentage"])
        worst_leg = min(leg_results, key=lambda x: x["return_percentage"])

        equal_final_val = equal_benchmark_curve[-1]["value"] if equal_benchmark_curve else total_initial
        equal_pnl = calculate_profit_loss(equal_final_val, total_initial)
        equal_ret_pct = calculate_return_percentage(equal_pnl, total_initial)

        sectors_used = list({l["sector"] for l in leg_results})
        overall_risk_explanation = (
            f"Combined scenario spans {len(leg_results)} stock(s) across {len(sectors_used)} sector(s) "
            f"({', '.join(sectors_used)}). Historical portfolio volatility is "
            f"{combined_risk['annualized_volatility_pct']}% (Max Drawdown: {combined_risk['max_drawdown_pct']}%, "
            f"Risk Profile: {combined_risk['risk_level']})."
        )

        result_payload = {
            "name": scenario_name,
            "mode": mode,
            "horizon_days": horizon_days,
            "initial_investment": total_initial,
            "hypothetical_final_value": combined_final_value,
            "profit_loss": combined_pnl,
            "return_percentage": combined_return_pct,
            "equal_weight_benchmark": {
                "initial_investment": total_initial,
                "hypothetical_final_value": equal_final_val,
                "profit_loss": equal_pnl,
                "return_percentage": equal_ret_pct,
            },
            "best_allocation": {
                "symbol": best_leg["symbol"],
                "return_percentage": best_leg["return_percentage"],
                "profit_loss": best_leg["profit_loss"],
            },
            "worst_allocation": {
                "symbol": worst_leg["symbol"],
                "return_percentage": worst_leg["return_percentage"],
                "profit_loss": worst_leg["profit_loss"],
            },
            "combined_risk": combined_risk,
            "risk_explanation": overall_risk_explanation,
            "allocations": leg_results,
            "timeline": {
                "dates": common_dates,
                "combined_values": [pt["value"] for pt in combined_curve],
                "equal_weight_values": [pt["value"] for pt in equal_benchmark_curve],
            },
            "disclaimer": SCENARIO_DISCLAIMER,
            "data_source": DATA_SOURCE_LABEL,
        }

        if save_to_db:
            with transaction_context() as tx_conn:
                cur = tx_conn.execute(
                    """
                    INSERT INTO investment_scenarios (
                        portfolio_id, name, scenario_type, horizon_days,
                        initial_investment, projected_value, profit_loss, return_pct,
                        config_json, results_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        portfolio_id,
                        scenario_name,
                        mode,
                        horizon_days,
                        total_initial,
                        combined_final_value,
                        combined_pnl,
                        combined_return_pct,
                        json.dumps(
                            {
                                "mode": mode,
                                "horizon_days": horizon_days,
                                "allocations": normalized,
                            }
                        ),
                        json.dumps(
                            {
                                "risk_explanation": overall_risk_explanation,
                                "best_symbol": best_leg["symbol"],
                                "worst_symbol": worst_leg["symbol"],
                            }
                        ),
                    ),
                )
                result_payload["saved_scenario_id"] = cur.lastrowid

        return result_payload
    finally:
        conn.close()


def list_saved_scenarios(portfolio_id: int = 1) -> list[dict[str, Any]]:
    """Return saved scenarios from SQLite."""
    conn = get_db_connection()
    try:
        rows = conn.execute(
            """
            SELECT *
            FROM investment_scenarios
            WHERE portfolio_id = ?
            ORDER BY created_at DESC, id DESC
            LIMIT 30;
            """,
            (portfolio_id,),
        ).fetchall()
        results = []
        for r in rows:
            try:
                cfg = json.loads(r["config_json"])
            except Exception:
                cfg = {}
            try:
                res = json.loads(r["results_json"])
            except Exception:
                res = {}
            results.append(
                {
                    "id": r["id"],
                    "portfolio_id": r["portfolio_id"],
                    "name": r["name"],
                    "scenario_type": r["scenario_type"],
                    "horizon_days": int(r["horizon_days"]),
                    "initial_investment": round(float(r["initial_investment"]), 2),
                    "projected_value": round(float(r["projected_value"]), 2),
                    "profit_loss": round(float(r["profit_loss"]), 2),
                    "return_pct": round(float(r["return_pct"]), 2),
                    "config": cfg,
                    "summary": res,
                    "created_at": r["created_at"],
                }
            )
        return results
    finally:
        conn.close()


def delete_saved_scenario(scenario_id: int, portfolio_id: int = 1) -> dict[str, Any]:
    """Delete a saved scenario by ID."""
    with transaction_context() as conn:
        cur = conn.execute(
            "DELETE FROM investment_scenarios WHERE id = ? AND portfolio_id = ?;",
            (scenario_id, portfolio_id),
        )
        if cur.rowcount == 0:
            raise PortfolioValidationError("Scenario not found.", "SCENARIO_NOT_FOUND", 404)
    return {"status": "success", "message": "Scenario removed."}
