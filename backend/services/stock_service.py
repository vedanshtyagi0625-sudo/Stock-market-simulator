"""
Stock Explorer & Market Simulation Service.
Handles stock listing, filtering, search, detailed historical OHLCV retrieval,
and simulated market price ticks.
"""

import random
from datetime import datetime
from typing import Any
from database.db import get_db_connection, transaction_context, SAMPLE_STOCKS, DATA_SOURCE_LABEL
from backend.calculations.financial_math import compute_series_risk_metrics


def _format_stock_row(row: Any) -> dict[str, Any]:
    curr = round(float(row["current_price"]), 2)
    prev = round(float(row["previous_price"]), 2)
    change = round(curr - prev, 2)
    change_pct = round((change / prev) * 100.0, 2) if prev > 0 else 0.0

    return {
        "id": row["id"],
        "symbol": row["symbol"],
        "company_name": row["company_name"],
        "sector": row["sector"],
        "current_price": curr,
        "previous_price": prev,
        "price_change": change,
        "percentage_change": change_pct,
        "day_high": round(float(row["day_high"]), 2),
        "day_low": round(float(row["day_low"]), 2),
        "week_52_high": round(float(row["week_52_high"]), 2),
        "week_52_low": round(float(row["week_52_low"]), 2),
        "volume": int(row["volume"]),
        "market_cap_cr": round(float(row["market_cap_cr"]), 2),
        "pe_ratio": round(float(row["pe_ratio"]), 2),
        "dividend_yield": round(float(row["dividend_yield"]), 2),
        "beta": round(float(row["beta"]), 2),
        "data_source": row["data_source"],
        "updated_at": row["updated_at"],
    }


def list_stocks(
    search: str = "",
    sector: str = "",
    sort_by: str = "symbol",
    sort_dir: str = "asc",
) -> dict[str, Any]:
    """List and filter stocks with calculated price changes and market breadth stats."""
    conn = get_db_connection()
    try:
        query = "SELECT * FROM stocks WHERE 1=1"
        params: list[Any] = []

        if search and search.strip():
            q = f"%{search.strip().upper()}%"
            query += " AND (UPPER(symbol) LIKE ? OR UPPER(company_name) LIKE ? OR UPPER(sector) LIKE ?)"
            params.extend([q, q, q])

        if sector and sector.strip() and sector.strip().upper() != "ALL":
            query += " AND UPPER(sector) = ?"
            params.append(sector.strip().upper())

        rows = conn.execute(query, params).fetchall()
        stocks = [_format_stock_row(r) for r in rows]

        # All available sectors for filter dropdown
        sector_rows = conn.execute(
            "SELECT DISTINCT sector FROM stocks ORDER BY sector ASC;"
        ).fetchall()
        sectors = [r["sector"] for r in sector_rows]

        # Sorting
        valid_sort_keys = {
            "symbol": lambda x: x["symbol"],
            "company_name": lambda x: x["company_name"],
            "current_price": lambda x: x["current_price"],
            "price_change": lambda x: x["price_change"],
            "percentage_change": lambda x: x["percentage_change"],
            "sector": lambda x: x["sector"],
            "market_cap_cr": lambda x: x["market_cap_cr"],
            "pe_ratio": lambda x: x["pe_ratio"],
            "volume": lambda x: x["volume"],
        }
        key_fn = valid_sort_keys.get(sort_by, valid_sort_keys["symbol"])
        reverse = str(sort_dir).lower() == "desc"
        stocks.sort(key=key_fn, reverse=reverse)

        advancers = sum(1 for s in stocks if s["price_change"] > 0)
        decliners = sum(1 for s in stocks if s["price_change"] < 0)
        unchanged = len(stocks) - advancers - decliners
        avg_change_pct = (
            round(sum(s["percentage_change"] for s in stocks) / len(stocks), 2)
            if stocks
            else 0.0
        )

        top_gainer = max(stocks, key=lambda s: s["percentage_change"]) if stocks else None
        top_loser = min(stocks, key=lambda s: s["percentage_change"]) if stocks else None

        return {
            "stocks": stocks,
            "count": len(stocks),
            "sectors": sectors,
            "data_source": DATA_SOURCE_LABEL,
            "market_summary": {
                "total_stocks": len(stocks),
                "advancers": advancers,
                "decliners": decliners,
                "unchanged": unchanged,
                "avg_change_pct": avg_change_pct,
                "top_gainer": top_gainer,
                "top_loser": top_loser,
            },
        }
    finally:
        conn.close()


def get_stock_details(symbol: str, days: int = 90, portfolio_id: int = 1) -> dict[str, Any] | None:
    """Retrieve complete stock profile, historical OHLCV series, risk metrics, and user holding."""
    if not symbol or not symbol.strip():
        return None

    clean_symbol = symbol.strip().upper()
    days = max(7, min(int(days or 90), 365))

    conn = get_db_connection()
    try:
        stock_row = conn.execute(
            "SELECT * FROM stocks WHERE UPPER(symbol) = ?;", (clean_symbol,)
        ).fetchone()
        if not stock_row:
            return None

        stock = _format_stock_row(stock_row)

        history_rows = conn.execute(
            """
            SELECT price_date, open_price, high_price, low_price, close_price, volume
            FROM stock_price_history
            WHERE UPPER(symbol) = ?
            ORDER BY price_date DESC
            LIMIT ?;
            """,
            (clean_symbol, days),
        ).fetchall()

        history = [
            {
                "date": r["price_date"],
                "open": round(float(r["open_price"]), 2),
                "high": round(float(r["high_price"]), 2),
                "low": round(float(r["low_price"]), 2),
                "close": round(float(r["close_price"]), 2),
                "volume": int(r["volume"]),
            }
            for r in reversed(history_rows)
        ]

        closes = [h["close"] for h in history]
        risk_metrics = compute_series_risk_metrics(closes)

        holding_row = conn.execute(
            """
            SELECT quantity, average_price
            FROM holdings
            WHERE portfolio_id = ? AND UPPER(symbol) = ?;
            """,
            (portfolio_id, clean_symbol),
        ).fetchone()

        user_position = None
        if holding_row and holding_row["quantity"] > 0:
            qty = int(holding_row["quantity"])
            avg_p = round(float(holding_row["average_price"]), 2)
            inv_v = round(qty * avg_p, 2)
            cur_v = round(qty * stock["current_price"], 2)
            pnl = round(cur_v - inv_v, 2)
            ret_pct = round((pnl / inv_v) * 100.0, 2) if inv_v > 0 else 0.0
            user_position = {
                "quantity": qty,
                "average_price": avg_p,
                "invested_value": inv_v,
                "current_value": cur_v,
                "profit_loss": pnl,
                "return_percentage": ret_pct,
            }

        return {
            "stock": stock,
            "history": history,
            "days": days,
            "risk_metrics": risk_metrics,
            "user_position": user_position,
            "data_source": stock["data_source"],
        }
    finally:
        conn.close()


def simulate_market_tick(volatility_scale: float = 1.0) -> dict[str, Any]:
    """
    Apply a realistic simulated price movement (-2.5% to +2.7% scaled by stock beta)
    across all stocks in the database so users can experience dynamic portfolio valuation changes.
    """
    volatility_scale = max(0.2, min(float(volatility_scale or 1.0), 3.0))
    today_str = datetime.now().date().isoformat()

    with transaction_context() as conn:
        rows = conn.execute("SELECT * FROM stocks;").fetchall()
        updated_count = 0

        for r in rows:
            stock_id = r["id"]
            symbol = r["symbol"]
            curr_price = float(r["current_price"])
            beta = float(r["beta"] or 1.0)

            # Random walk shock scaled by beta
            pct_move = random.gauss(0.0012, 0.0115 * beta * volatility_scale)
            pct_move = max(-0.045, min(0.048, pct_move))
            new_price = round(max(10.0, curr_price * (1.0 + pct_move)), 2)

            new_day_high = round(max(float(r["day_high"]), new_price), 2)
            new_day_low = round(min(float(r["day_low"]), new_price), 2)
            new_52_high = round(max(float(r["week_52_high"]), new_price), 2)
            new_52_low = round(min(float(r["week_52_low"]), new_price), 2)
            new_vol = int(r["volume"]) + random.randint(25000, 180000)

            conn.execute(
                """
                UPDATE stocks
                SET current_price = ?,
                    day_high = ?,
                    day_low = ?,
                    week_52_high = ?,
                    week_52_low = ?,
                    volume = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (
                    new_price,
                    new_day_high,
                    new_day_low,
                    new_52_high,
                    new_52_low,
                    new_vol,
                    stock_id,
                ),
            )

            # Update today's price history entry
            conn.execute(
                """
                INSERT INTO stock_price_history (
                    stock_id, symbol, price_date, open_price, high_price, low_price, close_price, volume
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(symbol, price_date) DO UPDATE SET
                    high_price = MAX(high_price, excluded.high_price),
                    low_price = MIN(low_price, excluded.low_price),
                    close_price = excluded.close_price,
                    volume = excluded.volume;
                """,
                (
                    stock_id,
                    symbol,
                    today_str,
                    float(r["previous_price"]),
                    new_day_high,
                    new_day_low,
                    new_price,
                    new_vol,
                ),
            )
            updated_count += 1

    return {
        "status": "success",
        "message": f"Simulated market price step applied to {updated_count} stocks.",
        "updated_count": updated_count,
        "timestamp": datetime.now().isoformat(),
    }


def reset_benchmark_prices() -> dict[str, Any]:
    """Reset stock prices back to their baseline benchmark reference values."""
    today_str = datetime.now().date().isoformat()
    with transaction_context() as conn:
        for s in SAMPLE_STOCKS:
            conn.execute(
                """
                UPDATE stocks
                SET current_price = ?,
                    previous_price = ?,
                    day_high = ?,
                    day_low = ?,
                    week_52_high = ?,
                    week_52_low = ?,
                    volume = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE symbol = ?;
                """,
                (
                    s["current_price"],
                    s["previous_price"],
                    s["day_high"],
                    s["day_low"],
                    s["week_52_high"],
                    s["week_52_low"],
                    s["volume"],
                    s["symbol"],
                ),
            )
            conn.execute(
                """
                UPDATE stock_price_history
                SET open_price = ?, high_price = ?, low_price = ?, close_price = ?, volume = ?
                WHERE symbol = ? AND price_date = ?;
                """,
                (
                    s["previous_price"],
                    s["day_high"],
                    s["day_low"],
                    s["current_price"],
                    s["volume"],
                    s["symbol"],
                    today_str,
                ),
            )
    return {
        "status": "success",
        "message": "Stock prices restored to baseline NSE reference dataset.",
    }
