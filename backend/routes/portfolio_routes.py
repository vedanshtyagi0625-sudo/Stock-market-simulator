"""Portfolio Management, Order Execution & Transaction History Routes."""

from flask import Blueprint, jsonify, request
from backend.services.portfolio_service import (
    get_portfolio_data,
    buy_stock,
    sell_stock,
    upsert_holding,
    remove_holding,
    get_transactions,
    reset_portfolio,
    PortfolioValidationError,
)

portfolio_bp = Blueprint("portfolio_bp", __name__)


@portfolio_bp.route("/api/portfolio", methods=["GET"])
def api_get_portfolio():
    """Retrieve complete portfolio valuation, holdings, and recent transactions."""
    try:
        portfolio_id = int(request.args.get("portfolio_id", 1))
        data = get_portfolio_data(portfolio_id=portfolio_id)
        return jsonify({"status": "success", **data})
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message, "details": exc.details}),
            exc.status_code,
        )


@portfolio_bp.route("/api/portfolio/buy", methods=["POST"])
def api_buy_stock():
    """Execute a virtual stock BUY transaction."""
    payload = request.get_json(silent=True)
    if not payload or not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "status": "error",
                    "code": "INVALID_PAYLOAD",
                    "message": "Request body must be valid JSON with 'symbol' and 'quantity'.",
                }
            ),
            400,
        )

    try:
        portfolio_id = int(payload.get("portfolio_id", 1))
        res = buy_stock(
            portfolio_id=portfolio_id,
            symbol=payload.get("symbol", ""),
            quantity=payload.get("quantity"),
            custom_price=payload.get("price"),
            notes=payload.get("notes", ""),
            idempotency_key=payload.get("idempotency_key"),
        )
        return jsonify(res), 200
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message, "details": exc.details}),
            exc.status_code,
        )
    except Exception as exc:
        return jsonify({"status": "error", "message": f"Buy order failed: {str(exc)}"}), 500


@portfolio_bp.route("/api/portfolio/sell", methods=["POST"])
def api_sell_stock():
    """Execute a virtual stock SELL transaction."""
    payload = request.get_json(silent=True)
    if not payload or not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "status": "error",
                    "code": "INVALID_PAYLOAD",
                    "message": "Request body must be valid JSON with 'symbol' and 'quantity'.",
                }
            ),
            400,
        )

    try:
        portfolio_id = int(payload.get("portfolio_id", 1))
        res = sell_stock(
            portfolio_id=portfolio_id,
            symbol=payload.get("symbol", ""),
            quantity=payload.get("quantity"),
            custom_price=payload.get("price"),
            notes=payload.get("notes", ""),
            idempotency_key=payload.get("idempotency_key"),
        )
        return jsonify(res), 200
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message, "details": exc.details}),
            exc.status_code,
        )
    except Exception as exc:
        return jsonify({"status": "error", "message": f"Sell order failed: {str(exc)}"}), 500


@portfolio_bp.route("/api/portfolio/holdings", methods=["POST"])
def api_add_or_update_holding():
    """Add or update a portfolio holding directly."""
    payload = request.get_json(silent=True) or {}
    try:
        portfolio_id = int(payload.get("portfolio_id", 1))
        reconcile_cash = bool(payload.get("reconcile_cash", True))
        res = upsert_holding(
            portfolio_id=portfolio_id,
            symbol=payload.get("symbol", ""),
            quantity=payload.get("quantity"),
            average_price=payload.get("average_price"),
            reconcile_cash=reconcile_cash,
        )
        return jsonify(res), 200
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message, "details": exc.details}),
            exc.status_code,
        )


@portfolio_bp.route("/api/portfolio/holdings/<symbol>", methods=["PUT"])
def api_update_holding(symbol: str):
    """Update an existing holding's quantity and average purchase price."""
    payload = request.get_json(silent=True) or {}
    try:
        portfolio_id = int(payload.get("portfolio_id", 1))
        reconcile_cash = bool(payload.get("reconcile_cash", True))
        res = upsert_holding(
            portfolio_id=portfolio_id,
            symbol=symbol,
            quantity=payload.get("quantity"),
            average_price=payload.get("average_price"),
            reconcile_cash=reconcile_cash,
        )
        return jsonify(res), 200
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message, "details": exc.details}),
            exc.status_code,
        )


@portfolio_bp.route("/api/portfolio/holdings/<symbol>", methods=["DELETE"])
def api_delete_holding(symbol: str):
    """Remove/liquidate a holding from the portfolio."""
    try:
        portfolio_id = int(request.args.get("portfolio_id", 1))
        res = remove_holding(portfolio_id=portfolio_id, symbol=symbol, liquidate_to_cash=True)
        return jsonify(res), 200
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message, "details": exc.details}),
            exc.status_code,
        )


@portfolio_bp.route("/api/portfolio/transactions", methods=["GET"])
def api_get_transactions():
    """Retrieve transaction history with optional symbol and type filters."""
    portfolio_id = int(request.args.get("portfolio_id", 1))
    symbol = request.args.get("symbol", "")
    tx_type = request.args.get("type", "")
    limit = int(request.args.get("limit", 250))
    data = get_transactions(portfolio_id=portfolio_id, symbol=symbol, tx_type=tx_type, limit=limit)
    return jsonify({"status": "success", **data})


@portfolio_bp.route("/api/portfolio/reset", methods=["POST"])
def api_reset_portfolio():
    """Reset portfolio to configurable virtual cash (defaults to ₹100,000)."""
    payload = request.get_json(silent=True) or {}
    try:
        portfolio_id = int(payload.get("portfolio_id", 1))
        initial_cash = float(payload.get("initial_cash", 100000.0))
        mode = str(payload.get("mode", "empty"))
        res = reset_portfolio(portfolio_id=portfolio_id, initial_cash=initial_cash, mode=mode)
        return jsonify(res), 200
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message, "details": exc.details}),
            exc.status_code,
        )
