"""Portfolio Analytics Routes."""

from flask import Blueprint, jsonify, request
from backend.services.portfolio_service import get_portfolio_analytics, PortfolioValidationError

analytics_bp = Blueprint("analytics_bp", __name__)


@analytics_bp.route("/api/analytics", methods=["GET"])
def api_get_analytics():
    """
    Return complete portfolio analytics:
    - Allocation breakdown
    - Stock-wise profit/loss
    - Sector allocation & diversification score
    - Daily, weekly, and monthly historical performance views
    - Investment distribution
    - Transaction analysis
    """
    try:
        portfolio_id = int(request.args.get("portfolio_id", 1))
        data = get_portfolio_analytics(portfolio_id=portfolio_id)
        return jsonify({"status": "success", **data})
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message, "details": exc.details}),
            exc.status_code,
        )
    except Exception as exc:
        return jsonify({"status": "error", "message": f"Analytics computation failed: {str(exc)}"}), 500
