# Stock Market Portfolio Simulator (QuantCrest)

An enterprise-grade, full-stack **Stock Market Portfolio Simulator** built with **Python (Flask)**, **SQLite**, **HTML5**, **CSS3**, and **Vanilla JavaScript**.

Designed for university financial engineering demonstrations and educational portfolio management, this platform preserves core portfolio calculation principles and CSV workflows while delivering a professional dark navy and white financial terminal UI, atomic database transactions, interactive analytics, hypothetical scenario backtesting, and an AI Financial Learning Assistant.

---

## 1. Technology Stack (Strict Compliance)

- **Frontend:** HTML5, CSS3, Vanilla JavaScript (`app.js`, `dashboard.js`, `portfolio.js`, `stocks.js`, `analytics.js`), Chart.js
- **Backend:** Python 3, Flask REST APIs
- **Database:** SQLite (`sqlite3` with persistent relational schema, foreign keys, indexes, and `BEGIN IMMEDIATE` atomic transactions)
- **Zero Prohibited Frameworks:** No React, Node.js, Express, Next.js, Angular, or Vue.

---

## 2. Project Structure

```text
stock-portfolio-simulator/
├── app.py                          # Main Flask application entry point
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variable template
├── README.md                       # Project documentation & setup instructions
├── frontend/
│   ├── index.html                  # Single-page enterprise financial terminal UI
│   ├── css/
│   │   └── style.css               # Dark Navy & White responsive stylesheet
│   └── js/
│       ├── app.js                  # Core state, router, CSV & AI assistant controller
│       ├── dashboard.js            # Main dashboard KPIs, charts & quick trade desk
│       ├── portfolio.js            # Virtual money portfolio, BUY/SELL modal & ledger
│       ├── stocks.js               # Stock explorer, search, market simulator & detail modal
│       └── analytics.js            # Portfolio analytics & Scenario Comparison Lab
├── backend/
│   ├── routes/                     # Modular Flask Blueprints (Dashboard, Stocks, Portfolio, Analytics, Scenarios, CSV, AI)
│   ├── services/                   # Business logic, validation & AI integration
│   └── calculations/
│       └── financial_math.py       # Core financial valuation, P&L, volatility & diversification formulas
├── database/
│   ├── db.py                       # SQLite connection manager, atomic transactions & seed dataset
│   ├── schema.sql                  # Relational schema (users, portfolios, stocks, holdings, transactions, history, scenarios)
│   └── portfolio_simulator.db      # Persistent SQLite database file (auto-created on startup)
├── data/
│   ├── sample_stocks.csv           # Sample stock dataset for CSV import testing
│   └── sample_portfolio_import.csv # Sample holdings CSV for import testing
├── reports/                        # Generated executive portfolio valuation CSV reports
├── tests/
│   └── test_simulator.py           # Automated end-to-end verification suite
├── docs/
│   └── ARCHITECTURE_AND_GUIDE.md   # Architecture, financial formulas & REST API reference
└── deployment/
    ├── Procfile                    # Gunicorn process file
    ├── render.yaml                 # Render cloud deployment blueprint
    ├── Dockerfile                  # Container build configuration
    └── DEPLOYMENT_GUIDE.md         # Step-by-step cloud deployment instructions
```

---

## 3. Quick Start (Local Execution in VS Code)

### Step 1: Open Project Folder
Open `/Users/alokkumar/.gemini/antigravity/scratch/stock-portfolio-simulator` as your active workspace in VS Code.

### Step 2: Create / Activate Virtual Environment & Install Dependencies
A pre-configured virtual environment (`./venv`) is already included. To create one from scratch on any machine:

```bash
python3 -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Step 3: Configure Optional Environment Variables
Copy `.env.example` to `.env` if you wish to configure optional `GEMINI_API_KEY` or `OPENAI_API_KEY` for cloud LLM responses:

```bash
cp .env.example .env
```
*(Note: If no API key is configured, the AI Financial Learning Assistant automatically runs its built-in context-aware Financial Learning Engine using your live SQLite portfolio data.)*

### Step 4: Run the Application Server
```bash
./venv/bin/python app.py
```

Open your browser at:
**http://127.0.0.1:5000**

---

## 4. Running Automated Tests

Run the full automated verification suite covering financial calculations, BUY/SELL validation, insufficient cash/holdings checks, CSV import/export, scenario comparison, and SQLite persistence across restarts:

```bash
./venv/bin/python -m unittest discover -s tests -v
```

---

## 5. Key Features Summary

1. **Main Dashboard:** Displays live SQLite-calculated Total Portfolio Value, Total Invested Capital, Available Virtual Cash (defaulting to ₹100,000), Unrealized & Realized P&L, Overall Return %, Active Stocks Held, Daily Performance, Best & Worst Performing Stocks, and Recent Transactions.
2. **Virtual Money Portfolio:** Supports buying/selling stocks, adding/updating/removing holdings, whole-share quantity validation, available virtual cash validation, owned-share sell protection, weighted-average cost calculation, and configurable portfolio reset.
3. **Stock Explorer:** 20 NSE reference blue-chip stocks with search, sector filters, sorting, 180-day interactive OHLCV price charts, risk metrics, and a 1-click **"Simulate Market Step"** button.
4. **Portfolio Analytics:** Asset allocation doughnut chart, stock-wise P&L bar chart, sector allocation & diversification score (0–100), Daily/Weekly/Monthly performance views, investment distribution, and transaction volume analysis.
5. **Scenario Comparison Lab:** Compare custom rupee allocations (e.g., ₹10,000 in TCS vs ₹20,000 in HDFCBANK), equal-weight baskets, or custom percentage allocations with historical backtest trajectories and volatility/drawdown explanations.
6. **CSV Data Management:** Export holdings, export transactions, download multi-section valuation reports, and validate/import stocks or holdings CSV files.
7. **AI Financial Learning Assistant:** Explains portfolio formulas, P&L, diversification, and financial concepts using live authorized portfolio context.
