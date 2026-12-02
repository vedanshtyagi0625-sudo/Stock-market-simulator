"""Stock Explorer, Search, Details & Market Simulation Routes."""

from flask import Blueprint, jsonify, request
from backend.services.stock_service import (
    list_stocks,
    get_stock_details,
    simulate_market_tick,
    reset_benchmark_prices,
)

stock_bp = Blueprint("stock_bp", __name__)


@stock_bp.route("/api/stocks", methods=["GET"])
def api_list_stocks():
    """List stocks with optional search, sector filter, and sorting."""
    search = request.args.get("search", "") or request.args.get("q", "")
    sector = request.args.get("sector", "")
    sort_by = request.args.get("sort_by", "symbol")
    sort_dir = request.args.get("sort_dir", "asc")

    data = list_stocks(search=search, sector=sector, sort_by=sort_by, sort_dir=sort_dir)
    return jsonify({"status": "success", **data})


@stock_bp.route("/api/stocks/search", methods=["GET"])
def api_search_stocks():
    """Dedicated stock search endpoint."""
    query = request.args.get("q", "") or request.args.get("search", "")
    sector = request.args.get("sector", "")
    data = list_stocks(search=query, sector=sector, sort_by="symbol", sort_dir="asc")
    return jsonify({"status": "success", **data})


@stock_bp.route("/api/stocks/<symbol>", methods=["GET"])
def api_get_stock_details(symbol: str):
    """Retrieve detailed stock quote, 180-day historical price series, and risk metrics."""
    days = int(request.args.get("days", 90))
    portfolio_id = int(request.args.get("portfolio_id", 1))
    details = get_stock_details(symbol=symbol, days=days, portfolio_id=portfolio_id)
    if not details:
        return (
            jsonify(
                {
                    "status": "error",
                    "code": "STOCK_NOT_FOUND",
                    "message": f"Stock '{symbol.upper()}' not found in simulator database.",
                }
            ),
            404,
        )
    return jsonify({"status": "success", **details})


@stock_bp.route("/api/stocks/simulate-tick", methods=["POST"])
def api_simulate_tick():
    """Trigger a simulated market price tick across all stocks."""
    payload = request.get_json(silent=True) or {}
    volatility = float(payload.get("volatility", 1.0))
    res = simulate_market_tick(volatility_scale=volatility)
    return jsonify(res)


@stock_bp.route("/api/stocks/reset-prices", methods=["POST"])
def api_reset_prices():
    """Restore stock prices to baseline reference benchmark values."""
    res = reset_benchmark_prices()
    return jsonify(res)
