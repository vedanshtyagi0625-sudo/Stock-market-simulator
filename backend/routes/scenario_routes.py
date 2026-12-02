"""Investment Scenario Comparison Routes."""

from flask import Blueprint, jsonify, request
from backend.services.scenario_service import (
    evaluate_scenario,
    list_saved_scenarios,
    delete_saved_scenario,
)
from backend.services.portfolio_service import PortfolioValidationError

scenario_bp = Blueprint("scenario_bp", __name__)


@scenario_bp.route("/api/scenarios", methods=["GET"])
def api_list_scenarios():
    """List saved hypothetical investment scenarios."""
    portfolio_id = int(request.args.get("portfolio_id", 1))
    items = list_saved_scenarios(portfolio_id=portfolio_id)
    return jsonify({"status": "success", "scenarios": items, "count": len(items)})


@scenario_bp.route("/api/scenarios/compare", methods=["POST"])
def api_compare_scenario():
    """Evaluate and optionally save a hypothetical investment scenario comparison."""
    payload = request.get_json(silent=True) or {}
    try:
        portfolio_id = int(payload.get("portfolio_id", 1))
        save = bool(payload.get("save", False))
        res = evaluate_scenario(payload=payload, portfolio_id=portfolio_id, save_to_db=save)
        return jsonify({"status": "success", **res})
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message, "details": exc.details}),
            exc.status_code,
        )
    except Exception as exc:
        return jsonify({"status": "error", "message": f"Scenario comparison failed: {str(exc)}"}), 500


@scenario_bp.route("/api/scenarios/<int:scenario_id>", methods=["DELETE"])
def api_delete_scenario(scenario_id: int):
    """Delete a saved scenario."""
    try:
        portfolio_id = int(request.args.get("portfolio_id", 1))
        res = delete_saved_scenario(scenario_id=scenario_id, portfolio_id=portfolio_id)
        return jsonify(res)
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message}),
            exc.status_code,
        )
