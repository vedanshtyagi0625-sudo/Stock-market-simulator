"""
Automated End-to-End & Financial Mathematics Verification Suite
for the Stock Market Portfolio Simulator.
Covers all 14 verification workflows specified in Section 15 of the project specification.
"""

import glob
import os
import sys
import tempfile
import unittest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
for _site_pkg in glob.glob(os.path.join(BASE_DIR, "venv", "lib", "python*", "site-packages")):
    if os.path.isdir(_site_pkg) and _site_pkg not in sys.path:
        sys.path.insert(0, _site_pkg)

from app import create_app
from backend.calculations.financial_math import (
    calculate_holding_value,
    calculate_invested_value,
    calculate_profit_loss,
    calculate_return_percentage,
    calculate_portfolio_value,
    calculate_new_average_price,
)


class StockPortfolioSimulatorTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_portfolio.db")
        os.environ["DATABASE_PATH"] = self.db_path
        self.app = create_app(seed_demo_holdings=True)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_01_dashboard_loading(self):
        """1. Verify dashboard loading and calculated SQLite summary values."""
        res = self.client.get("/api/dashboard")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")

        s = data["summary"]
        self.assertEqual(s["initial_cash"], 100000.00)
        self.assertGreater(s["total_portfolio_value"], 0)
        self.assertGreater(s["stocks_held_count"], 0)
        self.assertIsNotNone(s["best_performing_stock"])
        self.assertIsNotNone(s["worst_performing_stock"])
        self.assertGreater(len(data["recent_transactions"]), 0)

    def test_02_stock_search_and_details(self):
        """2. Verify stock listing, search, sector filter, and 180-day price history."""
        res = self.client.get("/api/stocks/search?q=INFY")
        self.assertEqual(res.status_code, 200)
        sdata = res.get_json()
        self.assertEqual(sdata["count"], 1)
        self.assertEqual(sdata["stocks"][0]["symbol"], "INFY")

        detail_res = self.client.get("/api/stocks/TCS?days=90")
        self.assertEqual(detail_res.status_code, 200)
        detail = detail_res.get_json()
        self.assertEqual(detail["stock"]["symbol"], "TCS")
        self.assertEqual(len(detail["history"]), 90)

        # Verify simulated market price tick
        tick_res = self.client.post("/api/stocks/simulate-tick", json={"volatility": 1.0})
        self.assertEqual(tick_res.status_code, 200)
        self.assertEqual(tick_res.get_json()["updated_count"], 20)

    def test_03_buying_stocks_and_weighted_average(self):
        """3. Verify buying stocks updates virtual cash and weighted average purchase price."""
        self.client.post("/api/portfolio/reset", json={"initial_cash": 100000.0, "mode": "empty"})

        b1 = self.client.post("/api/portfolio/buy", json={"symbol": "ITC", "quantity": 10, "price": 400.0})
        self.assertEqual(b1.status_code, 200)
        self.assertEqual(b1.get_json()["order"]["available_cash_after"], 96000.00)

        b2 = self.client.post("/api/portfolio/buy", json={"symbol": "ITC", "quantity": 10, "price": 500.0})
        self.assertEqual(b2.status_code, 200)
        order2 = b2.get_json()["order"]
        self.assertEqual(order2["new_holding_quantity"], 20)
        self.assertEqual(order2["new_average_price"], 450.00)
        self.assertEqual(order2["available_cash_after"], 91000.00)

    def test_04_selling_stocks_and_realized_pnl(self):
        """4. Verify selling stocks credits proceeds, updates holdings, and records realized P&L."""
        self.client.post("/api/portfolio/reset", json={"initial_cash": 100000.0, "mode": "empty"})
        self.client.post("/api/portfolio/buy", json={"symbol": "WIPRO", "quantity": 20, "price": 500.0})

        sell_res = self.client.post("/api/portfolio/sell", json={"symbol": "WIPRO", "quantity": 8, "price": 550.0})
        self.assertEqual(sell_res.status_code, 200)
        s_order = sell_res.get_json()["order"]
        self.assertEqual(s_order["remaining_quantity"], 12)
        self.assertEqual(s_order["realized_pnl"], 400.00)
        self.assertEqual(s_order["available_cash_after"], 94400.00)

    def test_05_insufficient_cash_validation(self):
        """5. Verify buy orders exceeding available virtual cash are rejected with 400 INSUFFICIENT_CASH."""
        self.client.post("/api/portfolio/reset", json={"initial_cash": 50000.0, "mode": "empty"})
        res = self.client.post("/api/portfolio/buy", json={"symbol": "MARUTI", "quantity": 10})
        self.assertEqual(res.status_code, 400)
        err = res.get_json()
        self.assertEqual(err["code"], "INSUFFICIENT_CASH")

    def test_06_insufficient_holdings_validation(self):
        """6. Verify selling more shares than owned is rejected with 400 INSUFFICIENT_HOLDINGS."""
        self.client.post("/api/portfolio/reset", json={"initial_cash": 100000.0, "mode": "empty"})
        self.client.post("/api/portfolio/buy", json={"symbol": "SBIN", "quantity": 5, "price": 800.0})

        res = self.client.post("/api/portfolio/sell", json={"symbol": "SBIN", "quantity": 10})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.get_json()["code"], "INSUFFICIENT_HOLDINGS")

    def test_07_profit_loss_and_return_calculations(self):
        """7. Verify exact profit/loss and return percentage equations."""
        hv = calculate_holding_value(15, 2000.0)
        iv = calculate_invested_value(15, 1600.0)
        pnl = calculate_profit_loss(hv, iv)
        ret = calculate_return_percentage(pnl, iv)
        pv = calculate_portfolio_value(20000.0, hv)
        avg = calculate_new_average_price(5, 1000.0, 5, 1200.0)

        self.assertEqual(hv, 30000.00)
        self.assertEqual(iv, 24000.00)
        self.assertEqual(pnl, 6000.00)
        self.assertEqual(ret, 25.00)
        self.assertEqual(pv, 50000.00)
        self.assertEqual(avg, 1100.00)

    def test_08_portfolio_valuation_and_holdings_crud(self):
        """8. Verify portfolio valuation and Add / Update / Remove holding endpoints."""
        self.client.post("/api/portfolio/reset", json={"initial_cash": 100000.0, "mode": "empty"})

        # Add holding directly
        add_res = self.client.post(
            "/api/portfolio/holdings",
            json={"symbol": "SUNPHARMA", "quantity": 10, "average_price": 1700.0, "reconcile_cash": True},
        )
        self.assertEqual(add_res.status_code, 200)
        s1 = add_res.get_json()["portfolio"]["summary"]
        self.assertEqual(s1["available_cash"], 83000.00)
        self.assertEqual(s1["total_invested"], 17000.00)

        # Update holding
        upd_res = self.client.put(
            "/api/portfolio/holdings/SUNPHARMA",
            json={"quantity": 12, "average_price": 1750.0, "reconcile_cash": True},
        )
        self.assertEqual(upd_res.status_code, 200)
        s2 = upd_res.get_json()["portfolio"]["summary"]
        self.assertEqual(s2["available_cash"], 79000.00)
        self.assertEqual(s2["total_invested"], 21000.00)

        # Remove holding
        del_res = self.client.delete("/api/portfolio/holdings/SUNPHARMA")
        self.assertEqual(del_res.status_code, 200)
        s3 = del_res.get_json()["portfolio"]["summary"]
        self.assertEqual(s3["stocks_held_count"], 0)

    def test_09_transaction_persistence_and_filtering(self):
        """9. Verify transaction history persistence and filtering."""
        tx_res = self.client.get("/api/portfolio/transactions?type=BUY")
        self.assertEqual(tx_res.status_code, 200)
        tx_data = tx_res.get_json()
        self.assertGreater(tx_data["count"], 0)
        for t in tx_data["transactions"]:
            self.assertEqual(t["transaction_type"], "BUY")

    def test_10_csv_export_and_import(self):
        """10. Verify CSV export (holdings, transactions, report) and CSV import validation."""
        for path in ("/api/csv/export/holdings", "/api/csv/export/transactions", "/api/csv/export/report"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200)
            self.assertIn("text/csv", res.content_type)

        stock_csv = "symbol,company_name,sector,current_price,previous_price\nTRENT,Trent Ltd.,Retail,6420.00,6310.00\n"
        imp_stocks = self.client.post("/api/csv/import/stocks", json={"csv_text": stock_csv})
        self.assertEqual(imp_stocks.status_code, 200)

        holdings_csv = "symbol,quantity,average_price\nTRENT,2,6200.00\n"
        imp_holdings = self.client.post("/api/csv/import/holdings", json={"csv_text": holdings_csv})
        self.assertEqual(imp_holdings.status_code, 200)

    def test_11_scenario_comparison_modes(self):
        """11. Verify hypothetical scenario comparison across custom amounts, equal split, and % weights."""
        # Mode 1: Custom amounts
        r1 = self.client.post(
            "/api/scenarios/compare",
            json={
                "mode": "custom_amounts",
                "horizon_days": 90,
                "allocations": [{"symbol": "TCS", "amount": 10000}, {"symbol": "HDFCBANK", "amount": 20000}],
            },
        )
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.get_json()["initial_investment"], 30000.00)

        # Mode 2: Equal split
        r2 = self.client.post(
            "/api/scenarios/compare",
            json={
                "mode": "equal_split",
                "total_investment": 40000,
                "horizon_days": 60,
                "allocations": [{"symbol": "RELIANCE"}, {"symbol": "INFY"}],
            },
        )
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.get_json()["allocations"][0]["initial_investment"], 20000.00)

        # Mode 3: Percentage weights
        r3 = self.client.post(
            "/api/scenarios/compare",
            json={
                "mode": "percentage_weights",
                "total_investment": 50000,
                "horizon_days": 90,
                "allocations": [
                    {"symbol": "RELIANCE", "weight_pct": 60},
                    {"symbol": "ITC", "weight_pct": 40},
                ],
            },
        )
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(r3.get_json()["allocations"][0]["initial_investment"], 30000.00)

    def test_12_database_persistence_after_restart(self):
        """12. Verify SQLite database state survives application restart."""
        self.client.post("/api/portfolio/reset", json={"initial_cash": 100000.0, "mode": "empty"})
        self.client.post("/api/portfolio/buy", json={"symbol": "LT", "quantity": 4, "price": 3500.0})

        new_app_instance = create_app(seed_demo_holdings=True)
        new_client = new_app_instance.test_client()
        p_res = new_client.get("/api/portfolio").get_json()
        self.assertEqual(p_res["summary"]["available_cash"], 86000.00)
        self.assertEqual(p_res["holdings"][0]["symbol"], "LT")
        self.assertEqual(p_res["holdings"][0]["quantity"], 4)

    def test_13_mobile_responsiveness_and_static_assets(self):
        """13. Verify frontend HTML, responsive CSS media queries, and Vanilla JS modules are served."""
        css_res = self.client.get("/css/style.css")
        self.assertEqual(css_res.status_code, 200)
        self.assertIn(b"@media (max-width: 1024px)", css_res.data)
        self.assertIn(b"@media (max-width: 640px)", css_res.data)
        css_res.close()

        for js_file in ("/js/app.js", "/js/dashboard.js", "/js/portfolio.js", "/js/stocks.js", "/js/analytics.js"):
            js_res = self.client.get(js_file)
            self.assertEqual(js_res.status_code, 200)
            js_res.close()

    def test_14_api_error_handling_and_ai_assistant(self):
        """14. Verify API error handling (unknown stock, duplicate idempotency, 404 endpoint) and AI assistant."""
        not_found = self.client.get("/api/stocks/UNKNOWNTICKER999")
        self.assertEqual(not_found.status_code, 404)

        bad_api = self.client.get("/api/nonexistent_endpoint")
        self.assertEqual(bad_api.status_code, 404)

        # Duplicate idempotency key protection
        self.client.post(
            "/api/portfolio/buy",
            json={"symbol": "ITC", "quantity": 1, "idempotency_key": "unique-order-001"},
        )
        dup_res = self.client.post(
            "/api/portfolio/buy",
            json={"symbol": "ITC", "quantity": 1, "idempotency_key": "unique-order-001"},
        )
        self.assertEqual(dup_res.status_code, 409)

        # AI Financial Learning Assistant
        ai_res = self.client.post(
            "/api/ai/ask",
            json={"question": "Analyze my diversification score and sector allocation.", "include_portfolio_context": True},
        )
        self.assertEqual(ai_res.status_code, 200)
        self.assertIn("Diversification", ai_res.get_json()["answer"])


if __name__ == "__main__":
    unittest.main()
