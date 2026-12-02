"""
SQLite Database Management & Seed Engine for Stock Market Portfolio Simulator.
Provides thread-safe connections, atomic transactions, schema initialization,
and deterministic historical & simulated market seed datasets.
"""

import glob
import os
import sys
import json
import math
import random
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
for _site_pkg in glob.glob(os.path.join(BASE_DIR, "venv", "lib", "python*", "site-packages")):
    if os.path.isdir(_site_pkg) and _site_pkg not in sys.path:
        sys.path.insert(0, _site_pkg)

from werkzeug.security import generate_password_hash
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "database", "portfolio_simulator.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")

DATA_SOURCE_LABEL = (
    "NSE India Historical Reference & Educational Simulation Dataset (Non-Live Market Prices)"
)

# 20 Representative Indian Blue-Chip Stocks for Simulation
SAMPLE_STOCKS = [
    {
        "symbol": "RELIANCE",
        "company_name": "Reliance Industries Ltd.",
        "sector": "Energy & Conglomerate",
        "current_price": 2985.40,
        "previous_price": 2942.15,
        "day_high": 3004.00,
        "day_low": 2935.00,
        "week_52_high": 3217.90,
        "week_52_low": 2220.30,
        "volume": 6842100,
        "market_cap_cr": 2019850.0,
        "pe_ratio": 28.4,
        "dividend_yield": 0.34,
        "beta": 1.08,
    },
    {
        "symbol": "TCS",
        "company_name": "Tata Consultancy Services Ltd.",
        "sector": "Information Technology",
        "current_price": 4142.75,
        "previous_price": 4088.50,
        "day_high": 4168.00,
        "day_low": 4075.20,
        "week_52_high": 4592.25,
        "week_52_low": 3311.00,
        "volume": 2415800,
        "market_cap_cr": 1498720.0,
        "pe_ratio": 31.2,
        "dividend_yield": 1.32,
        "beta": 0.82,
    },
    {
        "symbol": "HDFCBANK",
        "company_name": "HDFC Bank Ltd.",
        "sector": "Banking & Finance",
        "current_price": 1736.80,
        "previous_price": 1714.20,
        "day_high": 1749.50,
        "day_low": 1708.00,
        "week_52_high": 1794.00,
        "week_52_low": 1363.55,
        "volume": 14250900,
        "market_cap_cr": 1321450.0,
        "pe_ratio": 19.8,
        "dividend_yield": 1.12,
        "beta": 1.02,
    },
    {
        "symbol": "INFY",
        "company_name": "Infosys Ltd.",
        "sector": "Information Technology",
        "current_price": 1864.50,
        "previous_price": 1892.10,
        "day_high": 1898.00,
        "day_low": 1852.40,
        "week_52_high": 1975.00,
        "week_52_low": 1358.35,
        "volume": 5920400,
        "market_cap_cr": 774120.0,
        "pe_ratio": 27.6,
        "dividend_yield": 2.04,
        "beta": 0.89,
    },
    {
        "symbol": "ICICIBANK",
        "company_name": "ICICI Bank Ltd.",
        "sector": "Banking & Finance",
        "current_price": 1288.65,
        "previous_price": 1271.40,
        "day_high": 1296.00,
        "day_low": 1265.10,
        "week_52_high": 1362.35,
        "week_52_low": 970.15,
        "volume": 11340200,
        "market_cap_cr": 908450.0,
        "pe_ratio": 18.9,
        "dividend_yield": 0.78,
        "beta": 1.06,
    },
    {
        "symbol": "BHARTIARTL",
        "company_name": "Bharti Airtel Ltd.",
        "sector": "Telecommunications",
        "current_price": 1642.30,
        "previous_price": 1618.90,
        "day_high": 1655.00,
        "day_low": 1612.00,
        "week_52_high": 1779.00,
        "week_52_low": 960.25,
        "volume": 4891200,
        "market_cap_cr": 935800.0,
        "pe_ratio": 54.3,
        "dividend_yield": 0.49,
        "beta": 0.79,
    },
    {
        "symbol": "SBIN",
        "company_name": "State Bank of India",
        "sector": "Banking & Finance",
        "current_price": 838.45,
        "previous_price": 846.80,
        "day_high": 851.90,
        "day_low": 832.10,
        "week_52_high": 912.00,
        "week_52_low": 555.15,
        "volume": 16480300,
        "market_cap_cr": 748290.0,
        "pe_ratio": 11.4,
        "dividend_yield": 1.63,
        "beta": 1.24,
    },
    {
        "symbol": "LT",
        "company_name": "Larsen & Toubro Ltd.",
        "sector": "Infrastructure",
        "current_price": 3628.90,
        "previous_price": 3574.60,
        "day_high": 3648.00,
        "day_low": 3562.00,
        "week_52_high": 3919.90,
        "week_52_low": 2965.00,
        "volume": 1894500,
        "market_cap_cr": 498910.0,
        "pe_ratio": 36.1,
        "dividend_yield": 0.77,
        "beta": 1.14,
    },
    {
        "symbol": "ITC",
        "company_name": "ITC Ltd.",
        "sector": "FMCG",
        "current_price": 486.25,
        "previous_price": 482.10,
        "day_high": 489.80,
        "day_low": 480.50,
        "week_52_high": 528.50,
        "week_52_low": 399.35,
        "volume": 12750800,
        "market_cap_cr": 608120.0,
        "pe_ratio": 29.4,
        "dividend_yield": 2.83,
        "beta": 0.65,
    },
    {
        "symbol": "TATAMOTORS",
        "company_name": "Tata Motors Ltd.",
        "sector": "Automobile",
        "current_price": 918.60,
        "previous_price": 942.30,
        "day_high": 946.00,
        "day_low": 912.40,
        "week_52_high": 1179.00,
        "week_52_low": 696.20,
        "volume": 13520400,
        "market_cap_cr": 338140.0,
        "pe_ratio": 10.8,
        "dividend_yield": 0.65,
        "beta": 1.38,
    },
    {
        "symbol": "SUNPHARMA",
        "company_name": "Sun Pharmaceutical Industries Ltd.",
        "sector": "Pharmaceuticals",
        "current_price": 1848.70,
        "previous_price": 1826.40,
        "day_high": 1859.00,
        "day_low": 1819.50,
        "week_52_high": 1960.35,
        "week_52_low": 1185.00,
        "volume": 2180900,
        "market_cap_cr": 443560.0,
        "pe_ratio": 41.2,
        "dividend_yield": 0.73,
        "beta": 0.61,
    },
    {
        "symbol": "BAJFINANCE",
        "company_name": "Bajaj Finance Ltd.",
        "sector": "Banking & Finance",
        "current_price": 7124.50,
        "previous_price": 7038.20,
        "day_high": 7168.00,
        "day_low": 7015.00,
        "week_52_high": 7824.00,
        "week_52_low": 6187.80,
        "volume": 1142300,
        "market_cap_cr": 441020.0,
        "pe_ratio": 29.7,
        "dividend_yield": 0.51,
        "beta": 1.29,
    },
    {
        "symbol": "MARUTI",
        "company_name": "Maruti Suzuki India Ltd.",
        "sector": "Automobile",
        "current_price": 12180.00,
        "previous_price": 12045.50,
        "day_high": 12265.00,
        "day_low": 11998.00,
        "week_52_high": 13680.00,
        "week_52_low": 9832.00,
        "volume": 482100,
        "market_cap_cr": 382940.0,
        "pe_ratio": 27.3,
        "dividend_yield": 1.03,
        "beta": 0.94,
    },
    {
        "symbol": "HCLTECH",
        "company_name": "HCL Technologies Ltd.",
        "sector": "Information Technology",
        "current_price": 1832.40,
        "previous_price": 1809.75,
        "day_high": 1844.00,
        "day_low": 1802.00,
        "week_52_high": 1898.40,
        "week_52_low": 1235.00,
        "volume": 2845100,
        "market_cap_cr": 497210.0,
        "pe_ratio": 29.1,
        "dividend_yield": 2.84,
        "beta": 0.85,
    },
    {
        "symbol": "TITAN",
        "company_name": "Titan Company Ltd.",
        "sector": "Consumer Durables",
        "current_price": 3392.80,
        "previous_price": 3431.20,
        "day_high": 3445.00,
        "day_low": 3375.00,
        "week_52_high": 3886.95,
        "week_52_low": 3055.65,
        "volume": 1290400,
        "market_cap_cr": 301180.0,
        "pe_ratio": 86.4,
        "dividend_yield": 0.32,
        "beta": 0.91,
    },
    {
        "symbol": "ASIANPAINT",
        "company_name": "Asian Paints Ltd.",
        "sector": "Consumer Durables",
        "current_price": 2864.15,
        "previous_price": 2895.40,
        "day_high": 2908.00,
        "day_low": 2849.00,
        "week_52_high": 3422.95,
        "week_52_low": 2670.10,
        "volume": 1524000,
        "market_cap_cr": 274730.0,
        "pe_ratio": 53.8,
        "dividend_yield": 1.16,
        "beta": 0.72,
    },
    {
        "symbol": "WIPRO",
        "company_name": "Wipro Ltd.",
        "sector": "Information Technology",
        "current_price": 564.80,
        "previous_price": 556.20,
        "day_high": 569.40,
        "day_low": 553.00,
        "week_52_high": 584.90,
        "week_52_low": 378.85,
        "volume": 7820100,
        "market_cap_cr": 295410.0,
        "pe_ratio": 25.4,
        "dividend_yield": 0.18,
        "beta": 0.95,
    },
    {
        "symbol": "ADANIENT",
        "company_name": "Adani Enterprises Ltd.",
        "sector": "Energy & Conglomerate",
        "current_price": 2948.50,
        "previous_price": 2886.00,
        "day_high": 2972.00,
        "day_low": 2872.00,
        "week_52_high": 3743.90,
        "week_52_low": 2142.00,
        "volume": 2614900,
        "market_cap_cr": 336120.0,
        "pe_ratio": 82.1,
        "dividend_yield": 0.04,
        "beta": 1.65,
    },
    {
        "symbol": "KOTAKBANK",
        "company_name": "Kotak Mahindra Bank Ltd.",
        "sector": "Banking & Finance",
        "current_price": 1792.30,
        "previous_price": 1781.50,
        "day_high": 1806.00,
        "day_low": 1774.20,
        "week_52_high": 1942.00,
        "week_52_low": 1543.85,
        "volume": 4312000,
        "market_cap_cr": 356290.0,
        "pe_ratio": 19.2,
        "dividend_yield": 0.11,
        "beta": 0.97,
    },
    {
        "symbol": "DRREDDY",
        "company_name": "Dr. Reddy's Laboratories Ltd.",
        "sector": "Pharmaceuticals",
        "current_price": 1342.60,
        "previous_price": 1328.90,
        "day_high": 1354.00,
        "day_low": 1322.00,
        "week_52_high": 1421.50,
        "week_52_low": 1075.00,
        "volume": 1689200,
        "market_cap_cr": 111980.0,
        "pe_ratio": 20.4,
        "dividend_yield": 0.60,
        "beta": 0.58,
    },
]


def get_db_path() -> str:
    """Return active SQLite database file path."""
    return os.environ.get("DATABASE_PATH", DEFAULT_DB_PATH)


def get_db_connection() -> sqlite3.Connection:
    """Create a configured SQLite connection with Row factory and Foreign Keys."""
    db_path = get_db_path()
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def transaction_context():
    """
    Atomic database transaction context manager.
    Uses BEGIN IMMEDIATE to prevent write race conditions and guarantees rollback on error.
    """
    conn = get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE;")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _generate_historical_series(stock: dict, days: int = 180) -> list[dict]:
    """
    Generate a deterministic, realistic 180-day daily OHLCV price history ending
    at `previous_price` (yesterday) and `current_price` (today).
    """
    symbol = stock["symbol"]
    rng = random.Random(sum(ord(c) * (i + 1) for i, c in enumerate(symbol)) + 2026)

    end_price = float(stock["current_price"])
    prev_price = float(stock["previous_price"])
    beta = float(stock.get("beta", 1.0))
    daily_vol = 0.011 * max(0.6, min(beta, 1.5))

    # Work backward from prev_price for days - 2 steps so the final two days match prev_price and current_price
    closes = [0.0] * days
    closes[-1] = end_price
    closes[-2] = prev_price

    # Slight upward drift in history so earlier prices are realistic
    drift = 0.00055
    price = prev_price
    for idx in range(days - 3, -1, -1):
        shock = rng.gauss(drift, daily_vol)
        price = price / (1.0 + shock)
        price = max(stock["week_52_low"] * 0.92, min(stock["week_52_high"] * 1.04, price))
        closes[idx] = round(price, 2)

    today = datetime.now().date()
    records = []
    base_vol = int(stock.get("volume", 2500000))

    for i in range(days):
        dt = today - timedelta(days=(days - 1 - i))
        c_price = round(closes[i], 2)
        o_price = round(closes[i - 1] if i > 0 else c_price * (1.0 - rng.uniform(-0.008, 0.008)), 2)
        intraday_spread = max(0.004, abs(rng.gauss(0.009, 0.004)))
        h_price = round(max(o_price, c_price) * (1.0 + intraday_spread), 2)
        l_price = round(min(o_price, c_price) * (1.0 - intraday_spread), 2)
        if i == days - 1:
            h_price = round(float(stock["day_high"]), 2)
            l_price = round(float(stock["day_low"]), 2)
            o_price = round(prev_price, 2)
        vol = int(base_vol * rng.uniform(0.68, 1.42))
        records.append(
            {
                "symbol": symbol,
                "price_date": dt.isoformat(),
                "open_price": o_price,
                "high_price": h_price,
                "low_price": l_price,
                "close_price": c_price,
                "volume": vol,
            }
        )
    return records


def seed_portfolio_demo_positions(conn: sqlite3.Connection, portfolio_id: int, initial_cash: float = 100000.0):
    """
    Seed a realistic starter portfolio out of `initial_cash` (default ₹100,000.00)
    with genuine historical transactions so all dashboard KPIs, P&L calculations,
    best/worst performers, and charts are populated immediately from SQLite.
    """
    # Clear existing holdings and transactions for this portfolio
    conn.execute("DELETE FROM holdings WHERE portfolio_id = ?;", (portfolio_id,))
    conn.execute("DELETE FROM transactions WHERE portfolio_id = ?;", (portfolio_id,))

    # Starter transactions designed to fit comfortably inside ₹100,000.00 initial cash
    # Includes both winning positions and losing positions for realistic P&L analytics
    starter_trades = [
        {
            "symbol": "RELIANCE",
            "type": "BUY",
            "quantity": 6,
            "price": 2740.00,  # Current: 2985.40 -> Profit
            "days_ago": 45,
            "notes": "Initial core energy allocation",
        },
        {
            "symbol": "TCS",
            "type": "BUY",
            "quantity": 4,
            "price": 3890.00,  # Current: 4142.75 -> Profit
            "days_ago": 38,
            "notes": "IT bellwether long-term entry",
        },
        {
            "symbol": "HDFCBANK",
            "type": "BUY",
            "quantity": 10,
            "price": 1615.00,  # Current: 1736.80 -> Profit
            "days_ago": 30,
            "notes": "Private banking sector position",
        },
        {
            "symbol": "INFY",
            "type": "BUY",
            "quantity": 8,
            "price": 1925.00,  # Current: 1864.50 -> Unrealized Loss
            "days_ago": 21,
            "notes": "IT large-cap accumulation",
        },
        {
            "symbol": "TATAMOTORS",
            "type": "BUY",
            "quantity": 12,
            "price": 985.00,  # Current: 918.60 -> Unrealized Loss
            "days_ago": 14,
            "notes": "Auto EV momentum trade",
        },
        {
            "symbol": "BHARTIARTL",
            "type": "BUY",
            "quantity": 5,
            "price": 1490.00,  # Current: 1642.30 -> Profit
            "days_ago": 10,
            "notes": "Telecom 5G tariff growth position",
        },
        {
            "symbol": "HDFCBANK",
            "type": "SELL",
            "quantity": 2,
            "price": 1720.00,  # Partial profit booking (+210 realized P&L)
            "days_ago": 4,
            "notes": "Partial profit booking on banking rally",
        },
    ]

    cash = float(initial_cash)
    realized_total = 0.0
    holdings_state = {}

    now = datetime.now()

    for idx, trade in enumerate(starter_trades):
        symbol = trade["symbol"]
        stock_row = conn.execute(
            "SELECT id, company_name FROM stocks WHERE symbol = ?;", (symbol,)
        ).fetchone()
        if not stock_row:
            continue

        stock_id = stock_row["id"]
        company_name = stock_row["company_name"]
        qty = int(trade["quantity"])
        price = float(trade["price"])
        amount = round(qty * price, 2)
        ts = (now - timedelta(days=trade["days_ago"], hours=2)).strftime("%Y-%m-%d %H:%M:%S")

        if trade["type"] == "BUY":
            if cash < amount:
                continue
            cash = round(cash - amount, 2)
            prev = holdings_state.get(symbol, {"qty": 0, "avg": 0.0, "stock_id": stock_id})
            new_qty = prev["qty"] + qty
            new_avg = round(((prev["qty"] * prev["avg"]) + amount) / new_qty, 4)
            holdings_state[symbol] = {"qty": new_qty, "avg": new_avg, "stock_id": stock_id}
            realized_pnl = 0.0
        else:
            prev = holdings_state.get(symbol)
            if not prev or prev["qty"] < qty:
                continue
            cash = round(cash + amount, 2)
            realized_pnl = round((price - prev["avg"]) * qty, 2)
            realized_total = round(realized_total + realized_pnl, 2)
            prev["qty"] -= qty
            if prev["qty"] == 0:
                del holdings_state[symbol]

        conn.execute(
            """
            INSERT INTO transactions (
                portfolio_id, stock_id, symbol, company_name, transaction_type,
                quantity, price, total_amount, realized_pnl, cash_after, notes,
                idempotency_key, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                portfolio_id,
                stock_id,
                symbol,
                company_name,
                trade["type"],
                qty,
                price,
                amount,
                realized_pnl,
                cash,
                trade["notes"],
                f"seed-{portfolio_id}-{idx}-{symbol}",
                ts,
            ),
        )

    for symbol, h in holdings_state.items():
        if h["qty"] > 0:
            conn.execute(
                """
                INSERT INTO holdings (portfolio_id, stock_id, symbol, quantity, average_price)
                VALUES (?, ?, ?, ?, ?);
                """,
                (portfolio_id, h["stock_id"], symbol, h["qty"], round(h["avg"], 2)),
            )

    conn.execute(
        """
        UPDATE portfolios
        SET initial_cash = ?, available_cash = ?, realized_pnl = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?;
        """,
        (round(initial_cash, 2), round(cash, 2), round(realized_total, 2), portfolio_id),
    )


def _seed_sample_scenarios(conn: sqlite3.Connection, portfolio_id: int):
    """Seed two initial saved scenarios for the Scenario Comparison Lab."""
    existing = conn.execute(
        "SELECT COUNT(*) AS cnt FROM investment_scenarios WHERE portfolio_id = ?;",
        (portfolio_id,),
    ).fetchone()["cnt"]
    if existing > 0:
        return

    sample_scenarios = [
        {
            "name": "IT Leaders vs Private Banking (90-Day Backtest)",
            "scenario_type": "multi_stock_comparison",
            "horizon_days": 90,
            "initial_investment": 30000.0,
            "projected_value": 32490.0,
            "profit_loss": 2490.0,
            "return_pct": 8.30,
            "config_json": json.dumps(
                {
                    "horizon_days": 90,
                    "allocations": [
                        {"symbol": "TCS", "amount": 10000},
                        {"symbol": "HDFCBANK", "amount": 20000},
                    ],
                }
            ),
            "results_json": json.dumps(
                {
                    "summary": "Historical 90-day comparison of ₹10,000 in TCS and ₹20,000 in HDFCBANK",
                    "disclaimer": "Hypothetical historical simulation only. Past performance does not guarantee future returns.",
                }
            ),
        }
    ]

    for sc in sample_scenarios:
        conn.execute(
            """
            INSERT INTO investment_scenarios (
                portfolio_id, name, scenario_type, horizon_days,
                initial_investment, projected_value, profit_loss, return_pct,
                config_json, results_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                portfolio_id,
                sc["name"],
                sc["scenario_type"],
                sc["horizon_days"],
                sc["initial_investment"],
                sc["projected_value"],
                sc["profit_loss"],
                sc["return_pct"],
                sc["config_json"],
                sc["results_json"],
            ),
        )


def _write_sample_csv_files():
    """Ensure sample CSV files exist in data/ for import/export testing and user reference."""
    data_dir = os.path.join(BASE_DIR, "data")
    os.makedirs(data_dir, exist_ok=True)

    stocks_csv_path = os.path.join(data_dir, "sample_stocks.csv")
    if not os.path.exists(stocks_csv_path):
        lines = [
            "symbol,company_name,sector,current_price,previous_price,day_high,day_low,week_52_high,week_52_low,volume,market_cap_cr,pe_ratio"
        ]
        for s in SAMPLE_STOCKS[:10]:
            lines.append(
                f'{s["symbol"]},"{s["company_name"]}","{s["sector"]}",{s["current_price"]},{s["previous_price"]},'
                f'{s["day_high"]},{s["day_low"]},{s["week_52_high"]},{s["week_52_low"]},{s["volume"]},'
                f'{s["market_cap_cr"]},{s["pe_ratio"]}'
            )
        with open(stocks_csv_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    holdings_csv_path = os.path.join(data_dir, "sample_portfolio_import.csv")
    if not os.path.exists(holdings_csv_path):
        lines = [
            "symbol,quantity,average_price",
            "RELIANCE,5,2810.00",
            "TCS,3,3950.00",
            "ITC,20,455.00",
        ]
        with open(holdings_csv_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


def init_db(seed_demo_holdings: bool = True):
    """
    Initialize SQLite schema and seed default stocks, historical prices,
    default user, and default portfolio if not already present.
    """
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    conn = get_db_connection()
    try:
        conn.executescript(schema_sql)

        # 1. Seed default user if not exists
        user_row = conn.execute("SELECT id FROM users WHERE username = 'investor_pro';").fetchone()
        if not user_row:
            pw_hash = generate_password_hash("Portfolio@2026")
            cursor = conn.execute(
                """
                INSERT INTO users (username, email, password_hash, full_name, role)
                VALUES (?, ?, ?, ?, ?);
                """,
                (
                    "investor_pro",
                    "investor@quantcrest.sim",
                    pw_hash,
                    "Aarav Sharma (University Demo Account)",
                    "Portfolio Manager",
                ),
            )
            user_id = cursor.lastrowid
        else:
            user_id = user_row["id"]

        # 2. Seed stocks & 180-day price history if empty
        stock_count = conn.execute("SELECT COUNT(*) AS cnt FROM stocks;").fetchone()["cnt"]
        if stock_count == 0:
            for s in SAMPLE_STOCKS:
                cur = conn.execute(
                    """
                    INSERT INTO stocks (
                        symbol, company_name, sector, current_price, previous_price,
                        day_high, day_low, week_52_high, week_52_low, volume,
                        market_cap_cr, pe_ratio, dividend_yield, beta, data_source
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        s["symbol"],
                        s["company_name"],
                        s["sector"],
                        s["current_price"],
                        s["previous_price"],
                        s["day_high"],
                        s["day_low"],
                        s["week_52_high"],
                        s["week_52_low"],
                        s["volume"],
                        s["market_cap_cr"],
                        s["pe_ratio"],
                        s["dividend_yield"],
                        s["beta"],
                        DATA_SOURCE_LABEL,
                    ),
                )
                stock_id = cur.lastrowid
                history_rows = _generate_historical_series(s, days=180)
                conn.executemany(
                    """
                    INSERT OR IGNORE INTO stock_price_history (
                        stock_id, symbol, price_date, open_price, high_price,
                        low_price, close_price, volume
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    [
                        (
                            stock_id,
                            r["symbol"],
                            r["price_date"],
                            r["open_price"],
                            r["high_price"],
                            r["low_price"],
                            r["close_price"],
                            r["volume"],
                        )
                        for r in history_rows
                    ],
                )

        # 3. Seed default portfolio (Starting Virtual Cash = ₹100,000.00)
        port_row = conn.execute(
            "SELECT id FROM portfolios WHERE user_id = ? ORDER BY id ASC LIMIT 1;",
            (user_id,),
        ).fetchone()
        if not port_row:
            cur = conn.execute(
                """
                INSERT INTO portfolios (
                    user_id, name, description, initial_cash, available_cash, currency, is_active
                ) VALUES (?, ?, ?, ?, ?, 'INR', 1);
                """,
                (
                    user_id,
                    "Primary Virtual Equity Portfolio",
                    "Default ₹100,000 virtual capital simulation portfolio",
                    100000.00,
                    100000.00,
                ),
            )
            portfolio_id = cur.lastrowid
            if seed_demo_holdings:
                seed_portfolio_demo_positions(conn, portfolio_id, initial_cash=100000.00)
            _seed_sample_scenarios(conn, portfolio_id)

        conn.commit()
    finally:
        conn.close()

    _write_sample_csv_files()
