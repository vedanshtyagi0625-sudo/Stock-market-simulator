"""
Stock Market Portfolio Simulator - Main Flask Application Entry Point.
Connects the HTML5/CSS3/Vanilla JS Frontend, Python Financial Engine, and SQLite Database.

HOW TO RUN IN VS CODE:
1. Open this file (`app.py`) in VS Code.
2. Click the '▷ Run Python File' play button in the top-right corner,
   OR open the VS Code Terminal and run: python3 app.py
"""

import glob
import os
import socket
import sys
import threading
import webbrowser

# ============================================================================
# AUTO-BOOTSTRAP VIRTUAL ENVIRONMENT SITE-PACKAGES
# Ensures running `python3 app.py` or clicking VS Code's 'Run' button works
# immediately even if the user has not manually activated `./venv`!
# ============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

for site_pkg in glob.glob(os.path.join(BASE_DIR, "venv", "lib", "python*", "site-packages")):
    if os.path.isdir(site_pkg) and site_pkg not in sys.path:
        sys.path.insert(0, site_pkg)

# Also check fallback scratch venv on this machine if folder was moved without venv
_FALLBACK_VENV = "/Users/alokkumar/.gemini/antigravity/scratch/stock-portfolio-simulator/venv/lib/python3.13/site-packages"
if os.path.isdir(_FALLBACK_VENV) and _FALLBACK_VENV not in sys.path:
    sys.path.insert(0, _FALLBACK_VENV)

from flask import Flask, jsonify, request, send_from_directory
from dotenv import load_dotenv

load_dotenv(os.path.join(BASE_DIR, ".env"))

from database.db import init_db, get_db_path, DATA_SOURCE_LABEL
from backend.routes.dashboard_routes import dashboard_bp
from backend.routes.stock_routes import stock_bp
from backend.routes.portfolio_routes import portfolio_bp
from backend.routes.analytics_routes import analytics_bp
from backend.routes.scenario_routes import scenario_bp
from backend.routes.csv_routes import csv_bp
from backend.routes.ai_routes import ai_bp

FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


def create_app(seed_demo_holdings: bool = True) -> Flask:
    """Application factory for the Stock Market Portfolio Simulator."""
    app = Flask(
        __name__,
        static_folder=FRONTEND_DIR,
        static_url_path="",
    )
    app.config["SECRET_KEY"] = os.environ.get(
        "FLASK_SECRET_KEY", "quantcrest-portfolio-simulator-secret-key-2026"
    )
    app.config["JSON_SORT_KEYS"] = False

    # Initialize persistent SQLite database & seed reference dataset
    init_db(seed_demo_holdings=seed_demo_holdings)

    # Enable CORS so the frontend works seamlessly even if opened from VS Code Live Server (port 5500) or file://
    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        return response

    @app.before_request
    def handle_preflight():
        if request.method == "OPTIONS":
            resp = app.make_default_options_response()
            resp.headers["Access-Control-Allow-Origin"] = "*"
            resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
            resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            return resp

    # Register API blueprints
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(stock_bp)
    app.register_blueprint(portfolio_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(scenario_bp)
    app.register_blueprint(csv_bp)
    app.register_blueprint(ai_bp)

    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify(
            {
                "status": "healthy",
                "application": "Stock Market Portfolio Simulator",
                "database": os.path.basename(get_db_path()),
                "data_source": DATA_SOURCE_LABEL,
            }
        )

    @app.route("/", methods=["GET"])
    @app.route("/frontend/", methods=["GET"])
    @app.route("/frontend/index.html", methods=["GET"])
    def serve_index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.route("/frontend/<path:SubPath>", methods=["GET"])
    def serve_frontend_prefixed(SubPath: str):
        full_path = os.path.join(FRONTEND_DIR, SubPath)
        if os.path.isfile(full_path):
            return send_from_directory(FRONTEND_DIR, SubPath)
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.route("/<path:AssetPath>", methods=["GET"])
    def serve_static_assets(AssetPath: str):
        full_path = os.path.join(FRONTEND_DIR, AssetPath)
        if os.path.isfile(full_path):
            return send_from_directory(FRONTEND_DIR, AssetPath)
        if AssetPath.startswith("api/"):
            return (
                jsonify(
                    {
                        "status": "error",
                        "code": "ENDPOINT_NOT_FOUND",
                        "message": f"API endpoint '/{AssetPath}' does not exist.",
                    }
                ),
                404,
            )
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.errorhandler(404)
    def handle_404(err):
        return (
            jsonify(
                {
                    "status": "error",
                    "code": "NOT_FOUND",
                    "message": "The requested resource or endpoint was not found.",
                }
            ),
            404,
        )

    @app.errorhandler(405)
    def handle_405(err):
        return (
            jsonify(
                {
                    "status": "error",
                    "code": "METHOD_NOT_ALLOWED",
                    "message": "HTTP method not allowed for this endpoint.",
                }
            ),
            405,
        )

    @app.errorhandler(500)
    def handle_500(err):
        return (
            jsonify(
                {
                    "status": "error",
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected internal server error occurred.",
                }
            ),
            500,
        )

    return app


def _find_available_port(host: str, preferred_port: int = 5000) -> int:
    """Return preferred_port if free, otherwise find the next available port."""
    for candidate in [preferred_port, 5001, 5050, 8000, 8080]:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((host, candidate))
                return candidate
            except OSError:
                continue
    return preferred_port


app = create_app()

if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    preferred_port = int(os.environ.get("PORT", 5000))
    port = _find_available_port(host, preferred_port)
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    url = f"http://{host}:{port}"

    print("\n" + "=" * 68)
    print("  QUANTCREST - STOCK MARKET PORTFOLIO SIMULATOR IS RUNNING!")
    print(f"  Open in your browser:  {url}")
    print("  Press CTRL+C in this terminal to stop the server.")
    print("=" * 68 + "\n")

    if os.environ.get("NO_BROWSER", "0") != "1":
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    app.run(host=host, port=port, debug=debug)
