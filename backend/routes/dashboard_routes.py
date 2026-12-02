"""Dashboard API Routes."""

from flask import Blueprint, jsonify, request
from backend.services.portfolio_service import (
    get_portfolio_data,
    get_portfolio_analytics,
    PortfolioValidationError,
)
from backend.services.stock_service import list_stocks

dashboard_bp = Blueprint("dashboard_bp", __name__)


@dashboard_bp.route("/api/dashboard", methods=["GET"])
def get_dashboard():
    """
    Return complete calculated dashboard statistics from SQLite:
    - Total portfolio value
    - Total invested amount
    - Available virtual cash
    - Total profit and loss
    - Overall return percentage
    - Number of stocks held
    - Daily portfolio performance & equity curve
    - Best-performing stock
    - Worst-performing stock
    - Recent transactions
    - Market movers ticker
    """
    try:
        portfolio_id = int(request.args.get("portfolio_id", 1))
        analytics = get_portfolio_analytics(portfolio_id=portfolio_id)
        market_data = list_stocks(sort_by="percentage_change", sort_dir="desc")

        summary = analytics["summary"]
        holdings = analytics["holdings"]

        return jsonify(
            {
                "status": "success",
                "summary": summary,
                "holdings": holdings,
                "diversification": analytics["diversification"],
                "allocation": analytics["allocation"],
                "performance_views": analytics["performance_views"],
                "recent_transactions": analytics["transaction_analysis"]["recent"],
                "market_summary": market_data["market_summary"],
                "top_market_stocks": market_data["stocks"][:8],
                "data_source": market_data["data_source"],
            }
        )
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message, "details": exc.details}),
            exc.status_code,
        )
    except Exception as exc:
        return jsonify({"status": "error", "message": f"Failed to load dashboard: {str(exc)}"}), 500
