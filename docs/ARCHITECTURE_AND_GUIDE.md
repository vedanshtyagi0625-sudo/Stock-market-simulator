# Architecture & Financial Engineering Guide

## 1. System Architecture

The **QuantCrest Stock Market Portfolio Simulator** follows a strict 3-tier enterprise architecture:

1. **Presentation Layer (`frontend/`)**
   - Built strictly with **HTML5**, **CSS3**, and **Vanilla JavaScript** (`app.js`, `dashboard.js`, `portfolio.js`, `stocks.js`, `analytics.js`).
   - Uses **Chart.js** for interactive financial time-series, asset allocation doughnuts, stock-wise P&L bar charts, and multi-leg scenario comparison trajectories (with a built-in offline HTML5 Canvas fallback).
2. **Application & Financial Calculation Layer (`backend/` & `app.py`)**
   - **Flask REST API** organized into modular Blueprints (`backend/routes/`) and Business Services (`backend/services/`).
   - Pure mathematical engine (`backend/calculations/financial_math.py`) implementing exact cost-basis, unrealized/realized P&L, return percentage, annualized volatility ($\sigma \times \sqrt{252}$), maximum drawdown, and Herfindahl-Hirschman diversification scoring.
3. **Persistence Layer (`database/`)**
   - **SQLite 3** (`database/portfolio_simulator.db`) with `WAL` (Write-Ahead Logging), foreign key enforcement (`PRAGMA foreign_keys = ON`), check constraints, and `BEGIN IMMEDIATE` atomic transaction blocks to prevent race conditions or negative balances.

---

## 2. Core Financial Formulas

All dashboard, portfolio, and analytics figures are calculated dynamically from SQLite records:

- **Holding Value:**
  $$\text{Holding Value} = \text{Quantity} \times \text{Current Price}$$
- **Invested Value:**
  $$\text{Invested Value} = \text{Quantity} \times \text{Average Purchase Price}$$
- **Unrealized Profit / Loss:**
  $$\text{Profit/Loss} = \text{Current Holding Value} - \text{Invested Value}$$
- **Return Percentage:**
  $$\text{Return Percentage} = \left(\frac{\text{Profit/Loss}}{\text{Invested Value}}\right) \times 100$$
- **Total Portfolio Value:**
  $$\text{Portfolio Value} = \text{Available Virtual Cash} + \text{Total Holding Value}$$
- **Weighted Average Purchase Price (on BUY):**
  $$\text{New Avg Price} = \frac{(\text{Old Qty} \times \text{Old Avg Price}) + (\text{Buy Qty} \times \text{Buy Price})}{\text{Old Qty} + \text{Buy Qty}}$$
- **Realized Profit / Loss (on SELL):**
  $$\text{Realized P\&L} = (\text{Sell Execution Price} - \text{Average Purchase Price}) \times \text{Sold Quantity}$$

---

## 3. REST API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Application and SQLite health status |
| `GET` | `/api/dashboard` | Complete dashboard KPIs, best/worst stocks, allocation & performance series |
| `GET` | `/api/stocks` | List, filter, and sort all simulated stocks + market breadth summary |
| `GET` | `/api/stocks/search?q=<query>` | Search stocks by symbol, company name, or sector |
| `GET` | `/api/stocks/<symbol>?days=90` | Stock details, 180-day OHLCV history, risk metrics & user position |
| `POST` | `/api/stocks/simulate-tick` | Simulate a realistic market price step across all stocks |
| `POST` | `/api/stocks/reset-prices` | Restore stock prices to baseline reference benchmark |
| `GET` | `/api/portfolio` | Retrieve portfolio summary, enriched holdings, diversification & recent trades |
| `POST` | `/api/portfolio/buy` | Execute validated virtual stock BUY order |
| `POST` | `/api/portfolio/sell` | Execute validated virtual stock SELL order |
| `POST` | `/api/portfolio/holdings` | Add or update a holding directly |
| `PUT` | `/api/portfolio/holdings/<symbol>` | Update holding quantity and average purchase price |
| `DELETE` | `/api/portfolio/holdings/<symbol>` | Remove/liquidate a holding into virtual cash |
| `GET` | `/api/portfolio/transactions` | Filterable transaction history ledger |
| `POST` | `/api/portfolio/reset` | Reset portfolio to configurable virtual cash (default ₹100,000) |
| `GET` | `/api/analytics` | Portfolio allocation, stock-wise P&L, sector weights & Daily/Weekly/Monthly views |
| `GET` | `/api/scenarios` | List saved investment scenarios |
| `POST` | `/api/scenarios/compare` | Run and compare hypothetical investment scenarios |
| `DELETE` | `/api/scenarios/<id>` | Delete a saved scenario |
| `GET` | `/api/csv/export/holdings` | Export portfolio holdings as CSV |
| `GET` | `/api/csv/export/transactions` | Export transaction history as CSV |
| `GET` | `/api/csv/export/report` | Download comprehensive Portfolio Valuation Report CSV (saved to `reports/`) |
| `POST` | `/api/csv/import/stocks` | Validate and import stock dataset from CSV |
| `POST` | `/api/csv/import/holdings` | Validate and import portfolio holdings from CSV |
| `GET` | `/api/ai/status` | Check AI assistant configuration status |
| `POST` | `/api/ai/ask` | Ask the AI Financial Learning Assistant a question |
