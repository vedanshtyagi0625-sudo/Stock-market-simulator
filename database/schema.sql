-- ============================================================================
-- STOCK MARKET PORTFOLIO SIMULATOR - ENTERPRISE SQLITE SCHEMA
-- Persistent Relational Schema with Foreign Keys, Constraints & Indexes
-- ============================================================================

PRAGMA foreign_keys = ON;

-- 1. Users Table (Supports Authentication & Session Management)
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'Investor',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Portfolios Table (Configurable Virtual Money Portfolios, Default ₹100,000)
CREATE TABLE IF NOT EXISTS portfolios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT 'Virtual Equity Portfolio Simulation',
    initial_cash REAL NOT NULL DEFAULT 100000.00 CHECK (initial_cash >= 0),
    available_cash REAL NOT NULL DEFAULT 100000.00 CHECK (available_cash >= 0),
    realized_pnl REAL NOT NULL DEFAULT 0.00,
    currency TEXT NOT NULL DEFAULT 'INR',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 3. Stocks Table (Simulated & Historical Reference Market Master)
CREATE TABLE IF NOT EXISTS stocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL UNIQUE,
    company_name TEXT NOT NULL,
    sector TEXT NOT NULL,
    current_price REAL NOT NULL CHECK (current_price > 0),
    previous_price REAL NOT NULL CHECK (previous_price > 0),
    day_high REAL NOT NULL CHECK (day_high > 0),
    day_low REAL NOT NULL CHECK (day_low > 0),
    week_52_high REAL NOT NULL CHECK (week_52_high > 0),
    week_52_low REAL NOT NULL CHECK (week_52_low > 0),
    volume INTEGER NOT NULL DEFAULT 0,
    market_cap_cr REAL NOT NULL DEFAULT 0.0,
    pe_ratio REAL NOT NULL DEFAULT 0.0,
    dividend_yield REAL NOT NULL DEFAULT 0.0,
    beta REAL NOT NULL DEFAULT 1.0,
    data_source TEXT NOT NULL DEFAULT 'NSE Historical Reference & Educational Simulation Dataset',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Holdings Table (Active Positions in User Portfolio)
CREATE TABLE IF NOT EXISTS holdings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    portfolio_id INTEGER NOT NULL,
    stock_id INTEGER NOT NULL,
    symbol TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    average_price REAL NOT NULL CHECK (average_price > 0),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(portfolio_id, symbol),
    FOREIGN KEY (portfolio_id) REFERENCES portfolios(id) ON DELETE CASCADE,
    FOREIGN KEY (stock_id) REFERENCES stocks(id) ON DELETE CASCADE
);

-- 5. Transactions Table (Immutable Ledger of All Portfolio Operations)
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    portfolio_id INTEGER NOT NULL,
    stock_id INTEGER,
    symbol TEXT NOT NULL,
    company_name TEXT NOT NULL DEFAULT '',
    transaction_type TEXT NOT NULL CHECK (transaction_type IN ('BUY', 'SELL', 'ADD', 'UPDATE', 'REMOVE', 'RESET')),
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    price REAL NOT NULL CHECK (price >= 0),
    total_amount REAL NOT NULL,
    realized_pnl REAL NOT NULL DEFAULT 0.0,
    cash_after REAL NOT NULL DEFAULT 0.0,
    notes TEXT NOT NULL DEFAULT '',
    idempotency_key TEXT UNIQUE,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (portfolio_id) REFERENCES portfolios(id) ON DELETE CASCADE,
    FOREIGN KEY (stock_id) REFERENCES stocks(id) ON DELETE SET NULL
);

-- 6. Stock Price History Table (Daily Historical OHLCV Series for Charts & Scenarios)
CREATE TABLE IF NOT EXISTS stock_price_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stock_id INTEGER NOT NULL,
    symbol TEXT NOT NULL,
    price_date TEXT NOT NULL,
    open_price REAL NOT NULL,
    high_price REAL NOT NULL,
    low_price REAL NOT NULL,
    close_price REAL NOT NULL,
    volume INTEGER NOT NULL DEFAULT 0,
    UNIQUE(symbol, price_date),
    FOREIGN KEY (stock_id) REFERENCES stocks(id) ON DELETE CASCADE
);

-- 7. Investment Scenarios Table (Saved Hypothetical Investment Comparisons)
CREATE TABLE IF NOT EXISTS investment_scenarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    portfolio_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    scenario_type TEXT NOT NULL,
    horizon_days INTEGER NOT NULL DEFAULT 90,
    initial_investment REAL NOT NULL,
    projected_value REAL NOT NULL,
    profit_loss REAL NOT NULL,
    return_pct REAL NOT NULL,
    config_json TEXT NOT NULL,
    results_json TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (portfolio_id) REFERENCES portfolios(id) ON DELETE CASCADE
);

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_stocks_symbol ON stocks(symbol);
CREATE INDEX IF NOT EXISTS idx_stocks_sector ON stocks(sector);
CREATE INDEX IF NOT EXISTS idx_holdings_portfolio ON holdings(portfolio_id);
CREATE INDEX IF NOT EXISTS idx_holdings_symbol ON holdings(symbol);
CREATE INDEX IF NOT EXISTS idx_transactions_portfolio_time ON transactions(portfolio_id, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_transactions_symbol ON transactions(symbol);
CREATE INDEX IF NOT EXISTS idx_price_history_symbol_date ON stock_price_history(symbol, price_date ASC);
CREATE INDEX IF NOT EXISTS idx_scenarios_portfolio ON investment_scenarios(portfolio_id, created_at DESC);
