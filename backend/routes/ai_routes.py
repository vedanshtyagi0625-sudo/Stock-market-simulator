"""AI Financial Learning Assistant Routes."""

from flask import Blueprint, jsonify, request
from backend.services.ai_service import get_ai_status, ask_financial_assistant

ai_bp = Blueprint("ai_bp", __name__)


@ai_bp.route("/api/ai/status", methods=["GET"])
def api_ai_status():
    """Return AI assistant configuration status without exposing any API keys."""
    return jsonify({"status": "success", **get_ai_status()})


@ai_bp.route("/api/ai/ask", methods=["POST"])
def api_ai_ask():
    """Ask the AI Financial Learning Assistant a question."""
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("question") or payload.get("prompt") or "").strip()
    if not question:
        return (
            jsonify(
                {
                    "status": "error",
                    "code": "EMPTY_QUESTION",
                    "message": "Please enter a financial or portfolio question.",
                }
            ),
            400,
        )

    portfolio_id = int(payload.get("portfolio_id", 1))
    include_context = bool(payload.get("include_portfolio_context", True))
    res = ask_financial_assistant(
        question=question,
        portfolio_id=portfolio_id,
        include_portfolio_context=include_context,
    )
    return jsonify({"status": "success", **res})
