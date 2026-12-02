"""CSV Import, Export & Portfolio Report Download Routes."""

from flask import Blueprint, Response, jsonify, request
from backend.services.csv_service import (
    export_holdings_csv,
    export_transactions_csv,
    export_portfolio_report_csv,
    import_stocks_csv,
    import_holdings_csv,
)
from backend.services.portfolio_service import PortfolioValidationError

csv_bp = Blueprint("csv_bp", __name__)


@csv_bp.route("/api/csv/export/holdings", methods=["GET"])
def api_export_holdings_csv():
    """Download current portfolio holdings as a CSV file."""
    portfolio_id = int(request.args.get("portfolio_id", 1))
    csv_text, filename = export_holdings_csv(portfolio_id=portfolio_id)
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@csv_bp.route("/api/csv/export/transactions", methods=["GET"])
def api_export_transactions_csv():
    """Download complete transaction history as a CSV file."""
    portfolio_id = int(request.args.get("portfolio_id", 1))
    csv_text, filename = export_transactions_csv(portfolio_id=portfolio_id)
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@csv_bp.route("/api/csv/export/report", methods=["GET"])
def api_export_report_csv():
    """Download comprehensive Portfolio Valuation & Performance Report as CSV."""
    portfolio_id = int(request.args.get("portfolio_id", 1))
    csv_text, filename, _ = export_portfolio_report_csv(portfolio_id=portfolio_id)
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _extract_uploaded_csv_text() -> str:
    """Extract CSV text from either multipart file upload or JSON body."""
    if "file" in request.files:
        file_obj = request.files["file"]
        if not file_obj or not file_obj.filename:
            raise PortfolioValidationError("No CSV file selected for upload.", "MISSING_FILE")
        if not file_obj.filename.lower().endswith(".csv"):
            raise PortfolioValidationError(
                "Invalid file type. Please upload a valid .csv file.", "INVALID_FILE_EXTENSION"
            )
        try:
            return file_obj.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            raise PortfolioValidationError("File encoding error. Please use UTF-8 encoded CSV.", "ENCODING_ERROR")

    payload = request.get_json(silent=True) or {}
    if "csv_text" in payload or "csv_content" in payload:
        return str(payload.get("csv_text") or payload.get("csv_content") or "")

    raise PortfolioValidationError(
        "No CSV file or 'csv_text' payload provided in request.", "MISSING_CSV_INPUT"
    )


@csv_bp.route("/api/csv/import/stocks", methods=["POST"])
def api_import_stocks_csv():
    """Validate and import stock dataset from CSV."""
    try:
        csv_text = _extract_uploaded_csv_text()
        res = import_stocks_csv(csv_text)
        return jsonify(res), 200
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message, "details": exc.details}),
            exc.status_code,
        )
    except Exception as exc:
        return jsonify({"status": "error", "message": f"CSV import error: {str(exc)}"}), 400


@csv_bp.route("/api/csv/import/holdings", methods=["POST"])
def api_import_holdings_csv():
    """Validate and import portfolio holdings from CSV."""
    try:
        csv_text = _extract_uploaded_csv_text()
        portfolio_id = int(request.args.get("portfolio_id", 1))
        res = import_holdings_csv(csv_text=csv_text, portfolio_id=portfolio_id, reconcile_cash=True)
        return jsonify(res), 200
    except PortfolioValidationError as exc:
        return (
            jsonify({"status": "error", "code": exc.code, "message": exc.message, "details": exc.details}),
            exc.status_code,
        )
    except Exception as exc:
        return jsonify({"status": "error", "message": f"Holdings CSV import error: {str(exc)}"}), 400
