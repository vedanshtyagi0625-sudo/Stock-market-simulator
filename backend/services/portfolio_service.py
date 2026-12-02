"""
Portfolio Management, Order Execution & Analytics Service.
Implements atomic Buy/Sell transactions, Holding CRUD, Cash & Quantity validations,
Transaction Ledger, and Daily/Weekly/Monthly Portfolio Performance Analytics.
"""

from datetime import datetime
from typing import Any
from database.db import (
    get_db_connection,
    transaction_context,
    seed_portfolio_demo_positions,
    DATA_SOURCE_LABEL,
)
from backend.calculations.financial_math import (
    calculate_holding_value,
    calculate_invested_value,
    calculate_profit_loss,
    calculate_return_percentage,
    calculate_portfolio_value,
    calculate_new_average_price,
    calculate_realized_pnl,
    enrich_holding_metrics,
    compute_portfolio_summary,
    compute_diversification_metrics,
)


class PortfolioValidationError(Exception):
    """Custom exception for business rule and financial validation errors."""

    def __init__(self, message: str, code: str = "VALIDATION_ERROR", status_code: int = 400, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


def _validate_positive_int_quantity(quantity: Any) -> int:
    """Validate that share quantity is a strictly positive whole integer."""
    if quantity is None or isinstance(quantity, bool):
        raise PortfolioValidationError("Quantity is required and must be a positive whole number.", "INVALID_QUANTITY")
    try:
        val_float = float(quantity)
        val_int = int(val_float)
    except (ValueError, TypeError):
        raise PortfolioValidationError("Quantity must be a valid positive integer.", "INVALID_QUANTITY")

    if val_float != val_int or val_int <= 0:
        raise PortfolioValidationError(
            "Quantity must be a positive whole number of shares greater than zero.",
            "INVALID_QUANTITY",
        )
    if val_int > 1_000_000:
        raise PortfolioValidationError(
            "Single order quantity cannot exceed 1,000,000 shares.",
            "QUANTITY_LIMIT_EXCEEDED",
        )
    return val_int


def get_portfolio_data(portfolio_id: int = 1, tx_limit: int = 50) -> dict[str, Any]:
    """
    Fetch complete portfolio valuation, enriched holdings, diversification metrics,
    and recent transactions from SQLite.
    """
    conn = get_db_connection()
    try:
        port_row = conn.execute(
            "SELECT * FROM portfolios WHERE id = ?;", (portfolio_id,)
        ).fetchone()
        if not port_row:
            port_row = conn.execute("SELECT * FROM portfolios ORDER BY id ASC LIMIT 1;").fetchone()
            if not port_row:
                raise PortfolioValidationError("Portfolio not found.", "PORTFOLIO_NOT_FOUND", 404)
            portfolio_id = port_row["id"]

        holding_rows = conn.execute(
            """
            SELECT
                h.id, h.portfolio_id, h.stock_id, h.symbol, h.quantity, h.average_price,
                h.created_at, h.updated_at,
                s.company_name, s.sector, s.current_price, s.previous_price,
                s.day_high, s.day_low, s.beta, s.pe_ratio
            FROM holdings h
            JOIN stocks s ON h.stock_id = s.id
            WHERE h.portfolio_id = ? AND h.quantity > 0
            ORDER BY (h.quantity * s.current_price) DESC;
            """,
            (portfolio_id,),
        ).fetchall()

        enriched_holdings = [enrich_holding_metrics(dict(r)) for r in holding_rows]
        summary = compute_portfolio_summary(dict(port_row), enriched_holdings)
        diversification = compute_diversification_metrics(enriched_holdings)

        tx_rows = conn.execute(
            """
            SELECT
                id, portfolio_id, stock_id, symbol, company_name,
                transaction_type, quantity, price, total_amount,
                realized_pnl, cash_after, notes, timestamp
            FROM transactions
            WHERE portfolio_id = ?
            ORDER BY timestamp DESC, id DESC
            LIMIT ?;
            """,
            (portfolio_id, tx_limit),
        ).fetchall()

        transactions = [
            {
                "id": r["id"],
                "portfolio_id": r["portfolio_id"],
                "symbol": r["symbol"],
                "company_name": r["company_name"],
                "transaction_type": r["transaction_type"],
                "quantity": int(r["quantity"]),
                "price": round(float(r["price"]), 2),
                "total_amount": round(float(r["total_amount"]), 2),
                "realized_pnl": round(float(r["realized_pnl"]), 2),
                "cash_after": round(float(r["cash_after"]), 2),
                "notes": r["notes"],
                "timestamp": r["timestamp"],
            }
            for r in tx_rows
        ]

        return {
            "summary": summary,
            "holdings": enriched_holdings,
            "diversification": diversification,
            "recent_transactions": transactions,
            "data_source": DATA_SOURCE_LABEL,
        }
    finally:
        conn.close()


def buy_stock(
    portfolio_id: int,
    symbol: str,
    quantity: Any,
    custom_price: float | None = None,
    notes: str = "",
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    """
    Execute a virtual stock BUY order inside an atomic SQLite transaction.
    Validates symbol, positive whole quantity, and sufficient virtual cash.
    """
    if not symbol or not str(symbol).strip():
        raise PortfolioValidationError("Stock symbol is required.", "MISSING_SYMBOL")

    clean_symbol = str(symbol).strip().upper()
    qty = _validate_positive_int_quantity(quantity)

    with transaction_context() as conn:
        if idempotency_key:
            dup = conn.execute(
                "SELECT id FROM transactions WHERE idempotency_key = ?;", (idempotency_key,)
            ).fetchone()
            if dup:
                raise PortfolioValidationError(
                    "Duplicate order submission detected.", "DUPLICATE_TRANSACTION", 409
                )

        port_row = conn.execute(
            "SELECT * FROM portfolios WHERE id = ?;", (portfolio_id,)
        ).fetchone()
        if not port_row:
            raise PortfolioValidationError("Portfolio not found.", "PORTFOLIO_NOT_FOUND", 404)

        stock_row = conn.execute(
            "SELECT * FROM stocks WHERE UPPER(symbol) = ?;", (clean_symbol,)
        ).fetchone()
        if not stock_row:
            raise PortfolioValidationError(
                f"Stock '{clean_symbol}' does not exist in the market database.",
                "STOCK_NOT_FOUND",
                404,
            )

        exec_price = round(float(stock_row["current_price"]), 2)
        if custom_price is not None and str(custom_price).strip() != "":
            try:
                exec_price = round(float(custom_price), 2)
            except (ValueError, TypeError):
                raise PortfolioValidationError("Invalid execution price.", "INVALID_PRICE")
            if exec_price <= 0:
                raise PortfolioValidationError("Execution price must be greater than zero.", "INVALID_PRICE")

        total_cost = round(qty * exec_price, 2)
        available_cash = round(float(port_row["available_cash"]), 2)

        if total_cost > available_cash:
            shortfall = round(total_cost - available_cash, 2)
            raise PortfolioValidationError(
                f"Insufficient virtual cash to buy {qty} share(s) of {clean_symbol} at ₹{exec_price:,.2f}. "
                f"Required: ₹{total_cost:,.2f}, Available Cash: ₹{available_cash:,.2f} (Shortfall: ₹{shortfall:,.2f}).",
                "INSUFFICIENT_CASH",
                400,
                {
                    "required_amount": total_cost,
                    "available_cash": available_cash,
                    "shortfall": shortfall,
                    "symbol": clean_symbol,
                    "quantity": qty,
                    "price": exec_price,
                },
            )

        new_cash = round(available_cash - total_cost, 2)

        holding_row = conn.execute(
            "SELECT * FROM holdings WHERE portfolio_id = ? AND UPPER(symbol) = ?;",
            (portfolio_id, clean_symbol),
        ).fetchone()

        if holding_row:
            old_qty = int(holding_row["quantity"])
            old_avg = float(holding_row["average_price"])
            new_qty = old_qty + qty
            new_avg = calculate_new_average_price(old_qty, old_avg, qty, exec_price)
            conn.execute(
                """
                UPDATE holdings
                SET quantity = ?, average_price = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (new_qty, new_avg, holding_row["id"]),
            )
        else:
            new_qty = qty
            new_avg = exec_price
            conn.execute(
                """
                INSERT INTO holdings (portfolio_id, stock_id, symbol, quantity, average_price)
                VALUES (?, ?, ?, ?, ?);
                """,
                (portfolio_id, stock_row["id"], clean_symbol, new_qty, new_avg),
            )

        conn.execute(
            """
            UPDATE portfolios
            SET available_cash = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
            """,
            (new_cash, portfolio_id),
        )

        tx_notes = notes.strip() if notes else f"Market BUY order ({qty} shares @ ₹{exec_price:,.2f})"
        cur = conn.execute(
            """
            INSERT INTO transactions (
                portfolio_id, stock_id, symbol, company_name, transaction_type,
                quantity, price, total_amount, realized_pnl, cash_after, notes, idempotency_key
            ) VALUES (?, ?, ?, ?, 'BUY', ?, ?, ?, 0.0, ?, ?, ?);
            """,
            (
                portfolio_id,
                stock_row["id"],
                clean_symbol,
                stock_row["company_name"],
                qty,
                exec_price,
                total_cost,
                new_cash,
                tx_notes,
                idempotency_key,
            ),
        )
        tx_id = cur.lastrowid

    updated_portfolio = get_portfolio_data(portfolio_id)
    return {
        "status": "success",
        "message": f"Successfully bought {qty} share(s) of {clean_symbol} at ₹{exec_price:,.2f} (Total: ₹{total_cost:,.2f}).",
        "transaction_id": tx_id,
        "order": {
            "type": "BUY",
            "symbol": clean_symbol,
            "quantity": qty,
            "execution_price": exec_price,
            "total_amount": total_cost,
            "new_holding_quantity": new_qty,
            "new_average_price": new_avg,
            "available_cash_after": new_cash,
        },
        "portfolio": updated_portfolio,
    }


def sell_stock(
    portfolio_id: int,
    symbol: str,
    quantity: Any,
    custom_price: float | None = None,
    notes: str = "",
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    """
    Execute a virtual stock SELL order inside an atomic SQLite transaction.
    Prevents selling more shares than owned, updates available cash and realized P&L.
    """
    if not symbol or not str(symbol).strip():
        raise PortfolioValidationError("Stock symbol is required.", "MISSING_SYMBOL")

    clean_symbol = str(symbol).strip().upper()
    qty = _validate_positive_int_quantity(quantity)

    with transaction_context() as conn:
        if idempotency_key:
            dup = conn.execute(
                "SELECT id FROM transactions WHERE idempotency_key = ?;", (idempotency_key,)
            ).fetchone()
            if dup:
                raise PortfolioValidationError(
                    "Duplicate order submission detected.", "DUPLICATE_TRANSACTION", 409
                )

        port_row = conn.execute(
            "SELECT * FROM portfolios WHERE id = ?;", (portfolio_id,)
        ).fetchone()
        if not port_row:
            raise PortfolioValidationError("Portfolio not found.", "PORTFOLIO_NOT_FOUND", 404)

        stock_row = conn.execute(
            "SELECT * FROM stocks WHERE UPPER(symbol) = ?;", (clean_symbol,)
        ).fetchone()
        if not stock_row:
            raise PortfolioValidationError(
                f"Stock '{clean_symbol}' does not exist in the market database.",
                "STOCK_NOT_FOUND",
                404,
            )

        holding_row = conn.execute(
            "SELECT * FROM holdings WHERE portfolio_id = ? AND UPPER(symbol) = ?;",
            (portfolio_id, clean_symbol),
        ).fetchone()

        owned_qty = int(holding_row["quantity"]) if holding_row else 0
        if not holding_row or owned_qty < qty:
            raise PortfolioValidationError(
                f"Cannot sell {qty} share(s) of {clean_symbol}. You currently hold {owned_qty} share(s).",
                "INSUFFICIENT_HOLDINGS",
                400,
                {
                    "symbol": clean_symbol,
                    "requested_quantity": qty,
                    "owned_quantity": owned_qty,
                },
            )

        exec_price = round(float(stock_row["current_price"]), 2)
        if custom_price is not None and str(custom_price).strip() != "":
            try:
                exec_price = round(float(custom_price), 2)
            except (ValueError, TypeError):
                raise PortfolioValidationError("Invalid execution price.", "INVALID_PRICE")
            if exec_price <= 0:
                raise PortfolioValidationError("Execution price must be greater than zero.", "INVALID_PRICE")

        avg_buy_price = float(holding_row["average_price"])
        total_proceeds = round(qty * exec_price, 2)
        trade_realized_pnl = calculate_realized_pnl(qty, exec_price, avg_buy_price)

        available_cash = round(float(port_row["available_cash"]), 2)
        new_cash = round(available_cash + total_proceeds, 2)
        new_realized_pnl = round(float(port_row["realized_pnl"]) + trade_realized_pnl, 2)
        remaining_qty = owned_qty - qty

        if remaining_qty == 0:
            conn.execute("DELETE FROM holdings WHERE id = ?;", (holding_row["id"],))
        else:
            conn.execute(
                """
                UPDATE holdings
                SET quantity = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (remaining_qty, holding_row["id"]),
            )

        conn.execute(
            """
            UPDATE portfolios
            SET available_cash = ?, realized_pnl = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
            """,
            (new_cash, new_realized_pnl, portfolio_id),
        )

        tx_notes = (
            notes.strip()
            if notes
            else f"Market SELL order ({qty} shares @ ₹{exec_price:,.2f}, Realized P&L: ₹{trade_realized_pnl:+,.2f})"
        )
        cur = conn.execute(
            """
            INSERT INTO transactions (
                portfolio_id, stock_id, symbol, company_name, transaction_type,
                quantity, price, total_amount, realized_pnl, cash_after, notes, idempotency_key
            ) VALUES (?, ?, ?, ?, 'SELL', ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                portfolio_id,
                stock_row["id"],
                clean_symbol,
                stock_row["company_name"],
                qty,
                exec_price,
                total_proceeds,
                trade_realized_pnl,
                new_cash,
                tx_notes,
                idempotency_key,
            ),
        )
        tx_id = cur.lastrowid

    updated_portfolio = get_portfolio_data(portfolio_id)
    return {
        "status": "success",
        "message": (
            f"Successfully sold {qty} share(s) of {clean_symbol} at ₹{exec_price:,.2f} "
            f"(Proceeds: ₹{total_proceeds:,.2f}, Realized P&L: ₹{trade_realized_pnl:+,.2f})."
        ),
        "transaction_id": tx_id,
        "order": {
            "type": "SELL",
            "symbol": clean_symbol,
            "quantity": qty,
            "execution_price": exec_price,
            "total_amount": total_proceeds,
            "realized_pnl": trade_realized_pnl,
            "remaining_quantity": remaining_qty,
            "available_cash_after": new_cash,
        },
        "portfolio": updated_portfolio,
    }


def upsert_holding(
    portfolio_id: int,
    symbol: str,
    quantity: Any,
    average_price: Any,
    reconcile_cash: bool = True,
) -> dict[str, Any]:
    """
    Add or update a holding position directly (Add / Update Holdings functionality).
    Reconciles virtual cash delta so portfolio accounting remains consistent.
    """
    if not symbol or not str(symbol).strip():
        raise PortfolioValidationError("Stock symbol is required.", "MISSING_SYMBOL")

    clean_symbol = str(symbol).strip().upper()
    qty = _validate_positive_int_quantity(quantity)

    try:
        avg_price = round(float(average_price), 2)
    except (ValueError, TypeError):
        raise PortfolioValidationError("Average purchase price must be a valid positive number.", "INVALID_PRICE")

    if avg_price <= 0:
        raise PortfolioValidationError("Average purchase price must be greater than zero.", "INVALID_PRICE")

    with transaction_context() as conn:
        port_row = conn.execute("SELECT * FROM portfolios WHERE id = ?;", (portfolio_id,)).fetchone()
        if not port_row:
            raise PortfolioValidationError("Portfolio not found.", "PORTFOLIO_NOT_FOUND", 404)

        stock_row = conn.execute("SELECT * FROM stocks WHERE UPPER(symbol) = ?;", (clean_symbol,)).fetchone()
        if not stock_row:
            raise PortfolioValidationError(f"Stock '{clean_symbol}' not found.", "STOCK_NOT_FOUND", 404)

        existing = conn.execute(
            "SELECT * FROM holdings WHERE portfolio_id = ? AND UPPER(symbol) = ?;",
            (portfolio_id, clean_symbol),
        ).fetchone()

        old_cost = round(int(existing["quantity"]) * float(existing["average_price"]), 2) if existing else 0.0
        new_cost = round(qty * avg_price, 2)
        cost_delta = round(new_cost - old_cost, 2)

        available_cash = round(float(port_row["available_cash"]), 2)
        if reconcile_cash and cost_delta > available_cash:
            raise PortfolioValidationError(
                f"Insufficient virtual cash for holding adjustment. Additional ₹{cost_delta:,.2f} required, "
                f"but only ₹{available_cash:,.2f} is available.",
                "INSUFFICIENT_CASH",
            )

        new_cash = round(available_cash - cost_delta, 2) if reconcile_cash else available_cash
        tx_type = "UPDATE" if existing else "ADD"

        if existing:
            conn.execute(
                """
                UPDATE holdings
                SET quantity = ?, average_price = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (qty, avg_price, existing["id"]),
            )
        else:
            conn.execute(
                """
                INSERT INTO holdings (portfolio_id, stock_id, symbol, quantity, average_price)
                VALUES (?, ?, ?, ?, ?);
                """,
                (portfolio_id, stock_row["id"], clean_symbol, qty, avg_price),
            )

        conn.execute(
            "UPDATE portfolios SET available_cash = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
            (new_cash, portfolio_id),
        )

        conn.execute(
            """
            INSERT INTO transactions (
                portfolio_id, stock_id, symbol, company_name, transaction_type,
                quantity, price, total_amount, realized_pnl, cash_after, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0.0, ?, ?);
            """,
            (
                portfolio_id,
                stock_row["id"],
                clean_symbol,
                stock_row["company_name"],
                tx_type,
                qty,
                avg_price,
                new_cost,
                new_cash,
                f"Direct holding {tx_type.lower()} ({qty} shares @ ₹{avg_price:,.2f} avg cost)",
            ),
        )

    return {
        "status": "success",
        "message": f"Holding for {clean_symbol} {'updated' if tx_type == 'UPDATE' else 'added'} ({qty} shares @ ₹{avg_price:,.2f}).",
        "portfolio": get_portfolio_data(portfolio_id),
    }


def remove_holding(portfolio_id: int, symbol: str, liquidate_to_cash: bool = True) -> dict[str, Any]:
    """
    Remove an entire stock holding from the portfolio (liquidating at current market price into virtual cash).
    """
    if not symbol or not str(symbol).strip():
        raise PortfolioValidationError("Stock symbol is required.", "MISSING_SYMBOL")

    clean_symbol = str(symbol).strip().upper()
    with transaction_context() as conn:
        port_row = conn.execute("SELECT * FROM portfolios WHERE id = ?;", (portfolio_id,)).fetchone()
        if not port_row:
            raise PortfolioValidationError("Portfolio not found.", "PORTFOLIO_NOT_FOUND", 404)

        holding_row = conn.execute(
            """
            SELECT h.*, s.company_name, s.current_price
            FROM holdings h
            JOIN stocks s ON h.stock_id = s.id
            WHERE h.portfolio_id = ? AND UPPER(h.symbol) = ?;
            """,
            (portfolio_id, clean_symbol),
        ).fetchone()

        if not holding_row:
            raise PortfolioValidationError(
                f"Holding '{clean_symbol}' not found in portfolio.", "HOLDING_NOT_FOUND", 404
            )

        qty = int(holding_row["quantity"])
        curr_price = round(float(holding_row["current_price"]), 2)
        avg_price = round(float(holding_row["average_price"]), 2)
        proceeds = round(qty * curr_price, 2)
        realized_pnl = calculate_realized_pnl(qty, curr_price, avg_price) if liquidate_to_cash else 0.0

        new_cash = (
            round(float(port_row["available_cash"]) + proceeds, 2)
            if liquidate_to_cash
            else round(float(port_row["available_cash"]), 2)
        )
        new_realized = round(float(port_row["realized_pnl"]) + realized_pnl, 2)

        conn.execute("DELETE FROM holdings WHERE id = ?;", (holding_row["id"],))
        conn.execute(
            "UPDATE portfolios SET available_cash = ?, realized_pnl = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
            (new_cash, new_realized, portfolio_id),
        )

        conn.execute(
            """
            INSERT INTO transactions (
                portfolio_id, stock_id, symbol, company_name, transaction_type,
                quantity, price, total_amount, realized_pnl, cash_after, notes
            ) VALUES (?, ?, ?, ?, 'REMOVE', ?, ?, ?, ?, ?, ?);
            """,
            (
                portfolio_id,
                holding_row["stock_id"],
                clean_symbol,
                holding_row["company_name"],
                qty,
                curr_price,
                proceeds,
                realized_pnl,
                new_cash,
                f"Removed holding ({qty} shares liquidated @ ₹{curr_price:,.2f})",
            ),
        )

    return {
        "status": "success",
        "message": f"Removed {clean_symbol} ({qty} shares) from portfolio. Virtual cash credited: ₹{proceeds:,.2f}.",
        "portfolio": get_portfolio_data(portfolio_id),
    }


def get_transactions(
    portfolio_id: int = 1,
    symbol: str = "",
    tx_type: str = "",
    limit: int = 200,
) -> dict[str, Any]:
    """Retrieve filtered transaction history and summary statistics."""
    conn = get_db_connection()
    try:
        query = "SELECT * FROM transactions WHERE portfolio_id = ?"
        params: list[Any] = [portfolio_id]

        if symbol and symbol.strip():
            query += " AND UPPER(symbol) LIKE ?"
            params.append(f"%{symbol.strip().upper()}%")

        if tx_type and tx_type.strip() and tx_type.strip().upper() != "ALL":
            query += " AND UPPER(transaction_type) = ?"
            params.append(tx_type.strip().upper())

        query += " ORDER BY timestamp DESC, id DESC LIMIT ?"
        params.append(max(1, min(int(limit or 200), 1000)))

        rows = conn.execute(query, params).fetchall()
        transactions = [
            {
                "id": r["id"],
                "portfolio_id": r["portfolio_id"],
                "symbol": r["symbol"],
                "company_name": r["company_name"],
                "transaction_type": r["transaction_type"],
                "quantity": int(r["quantity"]),
                "price": round(float(r["price"]), 2),
                "total_amount": round(float(r["total_amount"]), 2),
                "realized_pnl": round(float(r["realized_pnl"]), 2),
                "cash_after": round(float(r["cash_after"]), 2),
                "notes": r["notes"],
                "timestamp": r["timestamp"],
            }
            for r in rows
        ]

        buy_txs = [t for t in transactions if t["transaction_type"] in ("BUY", "ADD")]
        sell_txs = [t for t in transactions if t["transaction_type"] in ("SELL", "REMOVE")]

        return {
            "transactions": transactions,
            "count": len(transactions),
            "stats": {
                "total_transactions": len(transactions),
                "buy_count": len(buy_txs),
                "sell_count": len(sell_txs),
                "total_buy_volume": round(sum(t["total_amount"] for t in buy_txs), 2),
                "total_sell_volume": round(sum(t["total_amount"] for t in sell_txs), 2),
                "net_realized_pnl": round(sum(t["realized_pnl"] for t in transactions), 2),
            },
        }
    finally:
        conn.close()


def reset_portfolio(
    portfolio_id: int = 1,
    initial_cash: float = 100000.0,
    mode: str = "empty",
) -> dict[str, Any]:
    """
    Reset portfolio to configurable virtual cash (default ₹100,000.00).
    Supports:
    - mode="empty": 100% cash portfolio with 0 holdings (fresh start)
    - mode="demo": ₹100,000 starting capital with sample blue-chip holdings
    """
    try:
        cash_val = round(float(initial_cash), 2)
    except (ValueError, TypeError):
        raise PortfolioValidationError("Initial virtual cash must be a valid number.", "INVALID_CASH")

    if cash_val < 1000.0 or cash_val > 100_000_000.0:
        raise PortfolioValidationError(
            "Configurable starting virtual cash must be between ₹1,000 and ₹10,00,00,000.",
            "INVALID_CASH_RANGE",
        )

    clean_mode = str(mode or "empty").strip().lower()

    with transaction_context() as conn:
        port_row = conn.execute("SELECT id FROM portfolios WHERE id = ?;", (portfolio_id,)).fetchone()
        if not port_row:
            raise PortfolioValidationError("Portfolio not found.", "PORTFOLIO_NOT_FOUND", 404)

        if clean_mode == "demo":
            seed_portfolio_demo_positions(conn, portfolio_id, initial_cash=cash_val)
            msg = f"Portfolio reset with ₹{cash_val:,.2f} initial capital and seeded with starter holdings."
        else:
            conn.execute("DELETE FROM holdings WHERE portfolio_id = ?;", (portfolio_id,))
            conn.execute("DELETE FROM transactions WHERE portfolio_id = ?;", (portfolio_id,))
            conn.execute(
                """
                UPDATE portfolios
                SET initial_cash = ?, available_cash = ?, realized_pnl = 0.0, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (cash_val, cash_val, portfolio_id),
            )
            msg = f"Portfolio reset to fresh ₹{cash_val:,.2f} virtual cash with 0 holdings."

    return {
        "status": "success",
        "message": msg,
        "mode": clean_mode,
        "portfolio": get_portfolio_data(portfolio_id),
    }


def get_portfolio_analytics(portfolio_id: int = 1) -> dict[str, Any]:
    """
    Compute comprehensive portfolio analytics:
    - Portfolio allocation (Holdings + Cash)
    - Stock-wise Profit/Loss
    - Sector allocation & Diversification score
    - Historical Portfolio Performance across Daily, Weekly, and Monthly views
    - Investment distribution (Invested vs Current Value)
    - Transaction analysis
    """
    portfolio_data = get_portfolio_data(portfolio_id, tx_limit=250)
    summary = portfolio_data["summary"]
    holdings = portfolio_data["holdings"]
    diversification = portfolio_data["diversification"]
    transactions = portfolio_data["recent_transactions"]

    conn = get_db_connection()
    try:
        # Build historical portfolio equity curve from stock_price_history (180 days)
        dates_rows = conn.execute(
            """
            SELECT DISTINCT price_date
            FROM stock_price_history
            ORDER BY price_date ASC;
            """
        ).fetchall()
        all_dates = [r["price_date"] for r in dates_rows]

        # Map symbol -> {date: close_price}
        price_map: dict[str, dict[str, float]] = {}
        if holdings:
            symbols = [h["symbol"] for h in holdings]
            placeholders = ",".join("?" for _ in symbols)
            hist_rows = conn.execute(
                f"""
                SELECT symbol, price_date, close_price
                FROM stock_price_history
                WHERE symbol IN ({placeholders})
                ORDER BY price_date ASC;
                """,
                symbols,
            ).fetchall()
            for r in hist_rows:
                price_map.setdefault(r["symbol"], {})[r["price_date"]] = float(r["close_price"])

        available_cash = summary["available_cash"]
        total_invested = summary["total_invested"]
        baseline_cost = round(available_cash + total_invested, 2)

        daily_series = []
        for dt in all_dates:
            eq_val = 0.0
            for h in holdings:
                sym = h["symbol"]
                qty = h["quantity"]
                px = price_map.get(sym, {}).get(dt, h["current_price"])
                eq_val += qty * px
            port_val = round(available_cash + eq_val, 2)
            pnl_val = round(port_val - baseline_cost, 2)
            ret_pct = round(((port_val - baseline_cost) / baseline_cost) * 100.0, 2) if baseline_cost > 0 else 0.0
            daily_series.append(
                {
                    "date": dt,
                    "portfolio_value": port_val,
                    "equity_value": round(eq_val, 2),
                    "invested_baseline": baseline_cost,
                    "profit_loss": pnl_val,
                    "return_pct": ret_pct,
                }
            )

        # Daily view: last 30 trading days
        daily_view = daily_series[-30:] if len(daily_series) >= 30 else daily_series

        # Weekly view: sample every 7 days across 180 days (plus final point)
        weekly_view = [daily_series[i] for i in range(0, len(daily_series), 7)]
        if daily_series and (not weekly_view or weekly_view[-1]["date"] != daily_series[-1]["date"]):
            weekly_view.append(daily_series[-1])

        # Monthly view: group by YYYY-MM (last trading day of each month)
        monthly_map: dict[str, dict[str, Any]] = {}
        for pt in daily_series:
            ym = pt["date"][:7]
            monthly_map[ym] = pt
        monthly_view = list(monthly_map.values())

        # Allocation breakdown (including Virtual Cash)
        allocation_items = [
            {
                "label": h["symbol"],
                "name": h["company_name"],
                "sector": h["sector"],
                "value": h["holding_value"],
                "weight_pct": h["weight_in_portfolio_pct"],
                "type": "EQUITY",
            }
            for h in holdings
        ]
        if summary["available_cash"] > 0:
            allocation_items.append(
                {
                    "label": "VIRTUAL CASH",
                    "name": "Available Uninvested Cash",
                    "sector": "Cash & Equivalents",
                    "value": summary["available_cash"],
                    "weight_pct": summary["cash_allocation_pct"],
                    "type": "CASH",
                }
            )

        # Stock-wise profit/loss breakdown
        stock_pnl_items = [
            {
                "symbol": h["symbol"],
                "company_name": h["company_name"],
                "sector": h["sector"],
                "quantity": h["quantity"],
                "average_price": h["average_price"],
                "current_price": h["current_price"],
                "invested_value": h["invested_value"],
                "current_value": h["holding_value"],
                "profit_loss": h["profit_loss"],
                "return_percentage": h["return_percentage"],
            }
            for h in holdings
        ]

        # Transaction analysis breakdown
        tx_by_type: dict[str, dict[str, float | int]] = {}
        for t in transactions:
            tt = t["transaction_type"]
            entry = tx_by_type.setdefault(tt, {"count": 0, "volume": 0.0, "realized_pnl": 0.0})
            entry["count"] = int(entry["count"]) + 1
            entry["volume"] = round(float(entry["volume"]) + t["total_amount"], 2)
            entry["realized_pnl"] = round(float(entry["realized_pnl"]) + t["realized_pnl"], 2)

        return {
            "summary": summary,
            "holdings": holdings,
            "allocation": allocation_items,
            "stock_pnl": stock_pnl_items,
            "sector_allocation": diversification.get("sector_breakdown", []),
            "diversification": diversification,
            "performance_views": {
                "daily": daily_view,
                "weekly": weekly_view,
                "monthly": monthly_view,
            },
            "investment_distribution": {
                "labels": [h["symbol"] for h in holdings],
                "invested_values": [h["invested_value"] for h in holdings],
                "current_values": [h["holding_value"] for h in holdings],
                "profit_losses": [h["profit_loss"] for h in holdings],
            },
            "transaction_analysis": {
                "by_type": tx_by_type,
                "total_count": len(transactions),
                "recent": transactions[:15],
            },
            "formulas_reference": {
                "holding_value": "Holding Value = Quantity × Current Price",
                "invested_value": "Invested Value = Quantity × Average Purchase Price",
                "profit_loss": "Profit/Loss = Current Value − Invested Value",
                "return_percentage": "Return Percentage = (Profit/Loss ÷ Invested Value) × 100",
                "portfolio_value": "Portfolio Value = Available Cash + Total Holding Value",
            },
        }
    finally:
        conn.close()
