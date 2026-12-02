"""
CSV Data Management & Portfolio Reporting Service.
Supports exporting holdings, transactions, and comprehensive portfolio valuation reports,
as well as validating and importing stock datasets and portfolio holdings from CSV files.
"""

import csv
import io
import os
from datetime import datetime
from typing import Any
from database.db import BASE_DIR, transaction_context, DATA_SOURCE_LABEL, _generate_historical_series
from backend.services.portfolio_service import (
    get_portfolio_data,
    get_transactions,
    upsert_holding,
    PortfolioValidationError,
)

REPORTS_DIR = os.path.join(BASE_DIR, "reports")


def export_holdings_csv(portfolio_id: int = 1) -> tuple[str, str]:
    """Generate CSV content and filename for current portfolio holdings."""
    pdata = get_portfolio_data(portfolio_id)
    holdings = pdata["holdings"]

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "symbol",
            "company_name",
            "sector",
            "quantity",
            "average_price",
            "current_price",
            "invested_value",
            "holding_value",
            "profit_loss",
            "return_percentage",
            "portfolio_weight_pct",
        ]
    )

    for h in holdings:
        writer.writerow(
            [
                h["symbol"],
                h["company_name"],
                h["sector"],
                h["quantity"],
                f"{h['average_price']:.2f}",
                f"{h['current_price']:.2f}",
                f"{h['invested_value']:.2f}",
                f"{h['holding_value']:.2f}",
                f"{h['profit_loss']:.2f}",
                f"{h['return_percentage']:.2f}",
                f"{h['weight_in_portfolio_pct']:.2f}",
            ]
        )

    filename = f"portfolio_holdings_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return output.getvalue(), filename


def export_transactions_csv(portfolio_id: int = 1) -> tuple[str, str]:
    """Generate CSV content and filename for portfolio transaction history."""
    tx_data = get_transactions(portfolio_id, limit=1000)
    transactions = tx_data["transactions"]

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "transaction_id",
            "timestamp",
            "symbol",
            "company_name",
            "transaction_type",
            "quantity",
            "price",
            "total_amount",
            "realized_pnl",
            "cash_after",
            "notes",
        ]
    )

    for t in transactions:
        writer.writerow(
            [
                t["id"],
                t["timestamp"],
                t["symbol"],
                t["company_name"],
                t["transaction_type"],
                t["quantity"],
                f"{t['price']:.2f}",
                f"{t['total_amount']:.2f}",
                f"{t['realized_pnl']:.2f}",
                f"{t['cash_after']:.2f}",
                t["notes"],
            ]
        )

    filename = f"portfolio_transactions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return output.getvalue(), filename


def export_portfolio_report_csv(portfolio_id: int = 1) -> tuple[str, str, str]:
    """
    Generate a comprehensive multi-section Portfolio Valuation & Performance CSV Report,
    persist a copy in `reports/`, and return (csv_content, filename, saved_path).
    """
    pdata = get_portfolio_data(portfolio_id, tx_limit=100)
    s = pdata["summary"]
    d = pdata["diversification"]
    holdings = pdata["holdings"]
    txs = pdata["recent_transactions"]

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["STOCK MARKET PORTFOLIO SIMULATOR - EXECUTIVE VALUATION REPORT"])
    writer.writerow(["Generated At", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
    writer.writerow(["Portfolio Name", s["portfolio_name"]])
    writer.writerow(["Data Source", DATA_SOURCE_LABEL])
    writer.writerow([])

    writer.writerow(["1. PORTFOLIO SUMMARY METRICS", "VALUE (INR / %)"])
    writer.writerow(["Total Portfolio Value (INR)", f"{s['total_portfolio_value']:.2f}"])
    writer.writerow(["Total Holding Value (INR)", f"{s['total_holding_value']:.2f}"])
    writer.writerow(["Total Invested Capital (INR)", f"{s['total_invested']:.2f}"])
    writer.writerow(["Available Virtual Cash (INR)", f"{s['available_cash']:.2f}"])
    writer.writerow(["Initial Virtual Capital (INR)", f"{s['initial_cash']:.2f}"])
    writer.writerow(["Total Unrealized Profit/Loss (INR)", f"{s['total_profit_loss']:.2f}"])
    writer.writerow(["Overall Return Percentage (%)", f"{s['overall_return_pct']:.2f}%"])
    writer.writerow(["Realized Profit/Loss (INR)", f"{s['realized_pnl']:.2f}"])
    writer.writerow(["Daily Portfolio P&L (INR)", f"{s['daily_pnl']:.2f}"])
    writer.writerow(["Number of Stocks Held", s["stocks_held_count"]])
    writer.writerow(["Diversification Score (0-100)", f"{d['score']} ({d['rating']})"])
    writer.writerow(
        [
            "Best Performing Stock",
            (
                f"{s['best_performing_stock']['symbol']} ({s['best_performing_stock']['return_percentage']:+.2f}%)"
                if s["best_performing_stock"]
                else "N/A"
            ),
        ]
    )
    writer.writerow(
        [
            "Worst Performing Stock",
            (
                f"{s['worst_performing_stock']['symbol']} ({s['worst_performing_stock']['return_percentage']:+.2f}%)"
                if s["worst_performing_stock"]
                else "N/A"
            ),
        ]
    )
    writer.writerow([])

    writer.writerow(["2. ACTIVE EQUITY HOLDINGS"])
    writer.writerow(
        [
            "Symbol",
            "Company Name",
            "Sector",
            "Quantity",
            "Avg Purchase Price (INR)",
            "Current Price (INR)",
            "Invested Value (INR)",
            "Current Holding Value (INR)",
            "Profit/Loss (INR)",
            "Return (%)",
            "Portfolio Weight (%)",
        ]
    )
    for h in holdings:
        writer.writerow(
            [
                h["symbol"],
                h["company_name"],
                h["sector"],
                h["quantity"],
                f"{h['average_price']:.2f}",
                f"{h['current_price']:.2f}",
                f"{h['invested_value']:.2f}",
                f"{h['holding_value']:.2f}",
                f"{h['profit_loss']:.2f}",
                f"{h['return_percentage']:.2f}",
                f"{h['weight_in_portfolio_pct']:.2f}",
            ]
        )
    writer.writerow([])

    writer.writerow(["3. SECTOR ALLOCATION BREAKDOWN"])
    writer.writerow(["Sector", "Market Value (INR)", "Equity Weight (%)"])
    for sec in d.get("sector_breakdown", []):
        writer.writerow([sec["sector"], f"{sec['value']:.2f}", f"{sec['weight_pct']:.2f}"])
    writer.writerow([])

    writer.writerow(["4. RECENT TRANSACTIONS"])
    writer.writerow(["ID", "Timestamp", "Type", "Symbol", "Quantity", "Price (INR)", "Total Amount (INR)", "Realized P&L (INR)"])
    for t in txs[:25]:
        writer.writerow(
            [
                t["id"],
                t["timestamp"],
                t["transaction_type"],
                t["symbol"],
                t["quantity"],
                f"{t['price']:.2f}",
                f"{t['total_amount']:.2f}",
                f"{t['realized_pnl']:.2f}",
            ]
        )

    content = output.getvalue()
    os.makedirs(REPORTS_DIR, exist_ok=True)
    filename = f"portfolio_valuation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    saved_path = os.path.join(REPORTS_DIR, filename)
    with open(saved_path, "w", encoding="utf-8") as f:
        f.write(content)

    return content, filename, saved_path


def import_stocks_csv(csv_text: str) -> dict[str, Any]:
    """
    Validate and import stock market data from CSV text.
    Required columns: symbol, company_name, sector, current_price (previous_price optional, defaults to current_price).
    """
    if not csv_text or not str(csv_text).strip():
        raise PortfolioValidationError("CSV file is empty or missing content.", "EMPTY_CSV")

    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    if not reader.fieldnames:
        raise PortfolioValidationError("CSV header row is missing.", "INVALID_CSV_HEADER")

    headers = {h.strip().lower(): h for h in reader.fieldnames if h}
    required_cols = {"symbol", "company_name", "sector", "current_price"}
    missing = required_cols - set(headers.keys())
    if missing:
        raise PortfolioValidationError(
            f"Invalid CSV format. Missing required column(s): {', '.join(sorted(missing))}. "
            f"Expected columns: symbol, company_name, sector, current_price, previous_price.",
            "MISSING_CSV_COLUMNS",
        )

    parsed_rows = []
    errors = []

    for idx, row in enumerate(reader, start=2):
        sym = str(row.get(headers["symbol"], "") or "").strip().upper()
        name = str(row.get(headers["company_name"], "") or "").strip()
        sector = str(row.get(headers["sector"], "") or "General").strip()
        raw_curr = row.get(headers["current_price"])
        raw_prev = row.get(headers.get("previous_price", ""), raw_curr)

        if not sym or not sym.isalnum():
            errors.append(f"Row {idx}: Invalid or missing stock symbol '{sym}'.")
            continue
        if not name:
            errors.append(f"Row {idx} ({sym}): Missing company_name.")
            continue

        try:
            curr_price = round(float(raw_curr), 2)
            prev_price = round(float(raw_prev if raw_prev not in (None, "") else curr_price), 2)
        except (ValueError, TypeError):
            errors.append(f"Row {idx} ({sym}): Non-numeric current_price or previous_price.")
            continue

        if curr_price <= 0 or prev_price <= 0:
            errors.append(f"Row {idx} ({sym}): Stock prices must be strictly positive (> 0).")
            continue

        day_high = round(float(row.get(headers.get("day_high", ""), max(curr_price, prev_price) * 1.01) or max(curr_price, prev_price) * 1.01), 2)
        day_low = round(float(row.get(headers.get("day_low", ""), min(curr_price, prev_price) * 0.99) or min(curr_price, prev_price) * 0.99), 2)
        w52_high = round(float(row.get(headers.get("week_52_high", ""), max(day_high, curr_price * 1.18)) or max(day_high, curr_price * 1.18)), 2)
        w52_low = round(float(row.get(headers.get("week_52_low", ""), min(day_low, curr_price * 0.78)) or min(day_low, curr_price * 0.78)), 2)
        volume = int(float(row.get(headers.get("volume", ""), 1500000) or 1500000))
        mcap = round(float(row.get(headers.get("market_cap_cr", ""), 100000.0) or 100000.0), 2)
        pe = round(float(row.get(headers.get("pe_ratio", ""), 22.5) or 22.5), 2)

        parsed_rows.append(
            {
                "symbol": sym,
                "company_name": name,
                "sector": sector,
                "current_price": curr_price,
                "previous_price": prev_price,
                "day_high": max(day_high, curr_price),
                "day_low": min(day_low, curr_price),
                "week_52_high": max(w52_high, curr_price),
                "week_52_low": min(w52_low, curr_price),
                "volume": max(0, volume),
                "market_cap_cr": max(0.0, mcap),
                "pe_ratio": max(0.0, pe),
                "dividend_yield": 0.8,
                "beta": 1.0,
            }
        )

    if errors and not parsed_rows:
        raise PortfolioValidationError(
            "CSV import failed validation: " + "; ".join(errors[:5]),
            "CSV_ROW_VALIDATION_ERROR",
            400,
            {"errors": errors},
        )

    if not parsed_rows:
        raise PortfolioValidationError("No valid stock rows found in CSV file.", "EMPTY_CSV_ROWS")

    inserted = 0
    updated = 0

    with transaction_context() as conn:
        for s in parsed_rows:
            existing = conn.execute(
                "SELECT id FROM stocks WHERE UPPER(symbol) = ?;", (s["symbol"],)
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE stocks
                    SET company_name = ?, sector = ?, current_price = ?, previous_price = ?,
                        day_high = ?, day_low = ?, week_52_high = ?, week_52_low = ?,
                        volume = ?, market_cap_cr = ?, pe_ratio = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                    """,
                    (
                        s["company_name"],
                        s["sector"],
                        s["current_price"],
                        s["previous_price"],
                        s["day_high"],
                        s["day_low"],
                        s["week_52_high"],
                        s["week_52_low"],
                        s["volume"],
                        s["market_cap_cr"],
                        s["pe_ratio"],
                        existing["id"],
                    ),
                )
                updated += 1
            else:
                cur = conn.execute(
                    """
                    INSERT INTO stocks (
                        symbol, company_name, sector, current_price, previous_price,
                        day_high, day_low, week_52_high, week_52_low, volume,
                        market_cap_cr, pe_ratio, dividend_yield, beta, data_source
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        s["symbol"],
                        s["company_name"],
                        s["sector"],
                        s["current_price"],
                        s["previous_price"],
                        s["day_high"],
                        s["day_low"],
                        s["week_52_high"],
                        s["week_52_low"],
                        s["volume"],
                        s["market_cap_cr"],
                        s["pe_ratio"],
                        s["dividend_yield"],
                        s["beta"],
                        "CSV Imported Custom Dataset (Simulated)",
                    ),
                )
                stock_id = cur.lastrowid
                history_rows = _generate_historical_series(s, days=180)
                conn.executemany(
                    """
                    INSERT OR IGNORE INTO stock_price_history (
                        stock_id, symbol, price_date, open_price, high_price,
                        low_price, close_price, volume
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    [
                        (
                            stock_id,
                            r["symbol"],
                            r["price_date"],
                            r["open_price"],
                            r["high_price"],
                            r["low_price"],
                            r["close_price"],
                            r["volume"],
                        )
                        for r in history_rows
                    ],
                )
                inserted += 1

    return {
        "status": "success",
        "message": f"Successfully imported {len(parsed_rows)} stock(s) ({inserted} added, {updated} updated).",
        "inserted_count": inserted,
        "updated_count": updated,
        "warnings": errors,
    }


def import_holdings_csv(
    csv_text: str, portfolio_id: int = 1, reconcile_cash: bool = True
) -> dict[str, Any]:
    """
    Validate and import portfolio holdings from CSV.
    Required columns: symbol, quantity, average_price.
    """
    if not csv_text or not str(csv_text).strip():
        raise PortfolioValidationError("Holdings CSV file is empty.", "EMPTY_CSV")

    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    if not reader.fieldnames:
        raise PortfolioValidationError("CSV header row is missing.", "INVALID_CSV_HEADER")

    headers = {h.strip().lower(): h for h in reader.fieldnames if h}
    required_cols = {"symbol", "quantity", "average_price"}
    missing = required_cols - set(headers.keys())
    if missing:
        raise PortfolioValidationError(
            f"Invalid Holdings CSV format. Missing required column(s): {', '.join(sorted(missing))}. "
            f"Expected columns: symbol, quantity, average_price.",
            "MISSING_CSV_COLUMNS",
        )

    imported = 0
    errors = []
    for idx, row in enumerate(reader, start=2):
        sym = str(row.get(headers["symbol"], "") or "").strip().upper()
        raw_qty = row.get(headers["quantity"])
        raw_avg = row.get(headers["average_price"])
        try:
            upsert_holding(
                portfolio_id=portfolio_id,
                symbol=sym,
                quantity=raw_qty,
                average_price=raw_avg,
                reconcile_cash=reconcile_cash,
            )
            imported += 1
        except PortfolioValidationError as exc:
            errors.append(f"Row {idx} ({sym}): {exc.message}")

    if imported == 0 and errors:
        raise PortfolioValidationError(
            "Failed to import holdings: " + "; ".join(errors[:5]),
            "CSV_HOLDINGS_IMPORT_FAILED",
            400,
            {"errors": errors},
        )

    return {
        "status": "success",
        "message": f"Imported {imported} holding position(s) from CSV.",
        "imported_count": imported,
        "warnings": errors,
        "portfolio": get_portfolio_data(portfolio_id),
    }
