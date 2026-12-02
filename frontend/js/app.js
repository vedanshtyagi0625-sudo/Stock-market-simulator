/**
 * app.js - Core Application Controller, Router, Formatting Utilities,
 * Dual-Mode API Client (Connects to Flask http://127.0.0.1:5000 + Built-in Local Fallback
 * so the app works via `python3 app.py`, VS Code Live Server "Go Live", or `file://`!),
 * CSV Import/Export Handlers, and AI Financial Learning Assistant Integration.
 */

// Lightweight Canvas Chart Fallback if CDN is unreachable in an offline network
if (typeof window.Chart === "undefined") {
    window.Chart = class OfflineCanvasChart {
        constructor(ctx, config) {
            this.ctx = ctx.getContext ? ctx.getContext("2d") : ctx;
            this.canvas = ctx.canvas || ctx;
            this.config = config || {};
            this.draw();
        }
        update() {
            this.draw();
        }
        destroy() {
            if (this.ctx && this.canvas) {
                this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
            }
        }
        draw() {
            if (!this.ctx || !this.canvas) return;
            const rect = this.canvas.parentElement
                ? this.canvas.parentElement.getBoundingClientRect()
                : { width: 480, height: 260 };
            this.canvas.width = Math.max(300, rect.width || 480);
            this.canvas.height = Math.max(200, rect.height || 260);
            const c = this.ctx;
            const w = this.canvas.width;
            const h = this.canvas.height;
            c.clearRect(0, 0, w, h);

            const datasets = (this.config.data && this.config.data.datasets) || [];
            if (!datasets.length || !datasets[0].data || !datasets[0].data.length) {
                c.fillStyle = "#64748b";
                c.font = "13px Inter, sans-serif";
                c.fillText("No chart data available", w / 2 - 65, h / 2);
                return;
            }

            const vals = datasets[0].data.map((v) => Number(v) || 0);
            const minV = Math.min(...vals);
            const maxV = Math.max(...vals);
            const range = maxV - minV || 1;
            const pad = 32;

            c.strokeStyle = "#1d4ed8";
            c.lineWidth = 2.2;
            c.beginPath();
            vals.forEach((v, idx) => {
                const x = pad + (idx / Math.max(1, vals.length - 1)) * (w - pad * 2);
                const y = h - pad - ((v - minV) / range) * (h - pad * 2);
                if (idx === 0) c.moveTo(x, y);
                else c.lineTo(x, y);
            });
            c.stroke();
        }
    };
}

// ============================================================================
// BUILT-IN LOCAL SIMULATION ENGINE (Seamless Fallback when opened via VS Code
// "Go Live" Live Server or file:// without starting Flask first)
// ============================================================================
const LocalSimulatorEngine = {
    STORAGE_KEY: "quantcrest_local_sim_db_v1",
    DATA_SOURCE: "NSE India Historical Reference & Educational Simulation Dataset (Non-Live Market Prices)",

    DEFAULT_STOCKS: [
        { id: 1, symbol: "RELIANCE", company_name: "Reliance Industries Ltd.", sector: "Energy & Conglomerate", current_price: 2985.40, previous_price: 2942.15, day_high: 3004.00, day_low: 2935.00, week_52_high: 3217.90, week_52_low: 2220.30, volume: 6842100, market_cap_cr: 2019850.0, pe_ratio: 28.4, dividend_yield: 0.34, beta: 1.08 },
        { id: 2, symbol: "TCS", company_name: "Tata Consultancy Services Ltd.", sector: "Information Technology", current_price: 4142.75, previous_price: 4088.50, day_high: 4168.00, day_low: 4075.20, week_52_high: 4592.25, week_52_low: 3311.00, volume: 2415800, market_cap_cr: 1498720.0, pe_ratio: 31.2, dividend_yield: 1.32, beta: 0.82 },
        { id: 3, symbol: "HDFCBANK", company_name: "HDFC Bank Ltd.", sector: "Banking & Finance", current_price: 1736.80, previous_price: 1714.20, day_high: 1749.50, day_low: 1708.00, week_52_high: 1794.00, week_52_low: 1363.55, volume: 14250900, market_cap_cr: 1321450.0, pe_ratio: 19.8, dividend_yield: 1.12, beta: 1.02 },
        { id: 4, symbol: "INFY", company_name: "Infosys Ltd.", sector: "Information Technology", current_price: 1864.50, previous_price: 1892.10, day_high: 1898.00, day_low: 1852.40, week_52_high: 1975.00, week_52_low: 1358.35, volume: 5920400, market_cap_cr: 774120.0, pe_ratio: 27.6, dividend_yield: 2.04, beta: 0.89 },
        { id: 5, symbol: "ICICIBANK", company_name: "ICICI Bank Ltd.", sector: "Banking & Finance", current_price: 1288.65, previous_price: 1271.40, day_high: 1296.00, day_low: 1265.10, week_52_high: 1362.35, week_52_low: 970.15, volume: 11340200, market_cap_cr: 908450.0, pe_ratio: 18.9, dividend_yield: 0.78, beta: 1.06 },
        { id: 6, symbol: "BHARTIARTL", company_name: "Bharti Airtel Ltd.", sector: "Telecommunications", current_price: 1642.30, previous_price: 1618.90, day_high: 1655.00, day_low: 1612.00, week_52_high: 1779.00, week_52_low: 960.25, volume: 4891200, market_cap_cr: 935800.0, pe_ratio: 54.3, dividend_yield: 0.49, beta: 0.79 },
        { id: 7, symbol: "SBIN", company_name: "State Bank of India", sector: "Banking & Finance", current_price: 838.45, previous_price: 846.80, day_high: 851.90, day_low: 832.10, week_52_high: 912.00, week_52_low: 555.15, volume: 16480300, market_cap_cr: 748290.0, pe_ratio: 11.4, dividend_yield: 1.63, beta: 1.24 },
        { id: 8, symbol: "LT", company_name: "Larsen & Toubro Ltd.", sector: "Infrastructure", current_price: 3628.90, previous_price: 3574.60, day_high: 3648.00, day_low: 3562.00, week_52_high: 3919.90, week_52_low: 2965.00, volume: 1894500, market_cap_cr: 498910.0, pe_ratio: 36.1, dividend_yield: 0.77, beta: 1.14 },
        { id: 9, symbol: "ITC", company_name: "ITC Ltd.", sector: "FMCG", current_price: 486.25, previous_price: 482.10, day_high: 489.80, day_low: 480.50, week_52_high: 528.50, week_52_low: 399.35, volume: 12750800, market_cap_cr: 608120.0, pe_ratio: 29.4, dividend_yield: 2.83, beta: 0.65 },
        { id: 10, symbol: "TATAMOTORS", company_name: "Tata Motors Ltd.", sector: "Automobile", current_price: 918.60, previous_price: 942.30, day_high: 946.00, day_low: 912.40, week_52_high: 1179.00, week_52_low: 696.20, volume: 13520400, market_cap_cr: 338140.0, pe_ratio: 10.8, dividend_yield: 0.65, beta: 1.38 },
        { id: 11, symbol: "SUNPHARMA", company_name: "Sun Pharmaceutical Industries Ltd.", sector: "Pharmaceuticals", current_price: 1848.70, previous_price: 1826.40, day_high: 1859.00, day_low: 1819.50, week_52_high: 1960.35, week_52_low: 1185.00, volume: 2180900, market_cap_cr: 443560.0, pe_ratio: 41.2, dividend_yield: 0.73, beta: 0.61 },
        { id: 12, symbol: "BAJFINANCE", company_name: "Bajaj Finance Ltd.", sector: "Banking & Finance", current_price: 7124.50, previous_price: 7038.20, day_high: 7168.00, day_low: 7015.00, week_52_high: 7824.00, week_52_low: 6187.80, volume: 1142300, market_cap_cr: 441020.0, pe_ratio: 29.7, dividend_yield: 0.51, beta: 1.29 },
        { id: 13, symbol: "MARUTI", company_name: "Maruti Suzuki India Ltd.", sector: "Automobile", current_price: 12180.00, previous_price: 12045.50, day_high: 12265.00, day_low: 11998.00, week_52_high: 13680.00, week_52_low: 9832.00, volume: 482100, market_cap_cr: 382940.0, pe_ratio: 27.3, dividend_yield: 1.03, beta: 0.94 },
        { id: 14, symbol: "HCLTECH", company_name: "HCL Technologies Ltd.", sector: "Information Technology", current_price: 1832.40, previous_price: 1809.75, day_high: 1844.00, day_low: 1802.00, week_52_high: 1898.40, week_52_low: 1235.00, volume: 2845100, market_cap_cr: 497210.0, pe_ratio: 29.1, dividend_yield: 2.84, beta: 0.85 },
        { id: 15, symbol: "TITAN", company_name: "Titan Company Ltd.", sector: "Consumer Durables", current_price: 3392.80, previous_price: 3431.20, day_high: 3445.00, day_low: 3375.00, week_52_high: 3886.95, week_52_low: 3055.65, volume: 1290400, market_cap_cr: 301180.0, pe_ratio: 86.4, dividend_yield: 0.32, beta: 0.91 },
        { id: 16, symbol: "ASIANPAINT", company_name: "Asian Paints Ltd.", sector: "Consumer Durables", current_price: 2864.15, previous_price: 2895.40, day_high: 2908.00, day_low: 2849.00, week_52_high: 3422.95, week_52_low: 2670.10, volume: 1524000, market_cap_cr: 274730.0, pe_ratio: 53.8, dividend_yield: 1.16, beta: 0.72 },
        { id: 17, symbol: "WIPRO", company_name: "Wipro Ltd.", sector: "Information Technology", current_price: 564.80, previous_price: 556.20, day_high: 569.40, day_low: 553.00, week_52_high: 584.90, week_52_low: 378.85, volume: 7820100, market_cap_cr: 295410.0, pe_ratio: 25.4, dividend_yield: 0.18, beta: 0.95 },
        { id: 18, symbol: "ADANIENT", company_name: "Adani Enterprises Ltd.", sector: "Energy & Conglomerate", current_price: 2948.50, previous_price: 2886.00, day_high: 2972.00, day_low: 2872.00, week_52_high: 3743.90, week_52_low: 2142.00, volume: 2614900, market_cap_cr: 336120.0, pe_ratio: 82.1, dividend_yield: 0.04, beta: 1.65 },
        { id: 19, symbol: "KOTAKBANK", company_name: "Kotak Mahindra Bank Ltd.", sector: "Banking & Finance", current_price: 1792.30, previous_price: 1781.50, day_high: 1806.00, day_low: 1774.20, week_52_high: 1942.00, week_52_low: 1543.85, volume: 4312000, market_cap_cr: 356290.0, pe_ratio: 19.2, dividend_yield: 0.11, beta: 0.97 },
        { id: 20, symbol: "DRREDDY", company_name: "Dr. Reddy's Laboratories Ltd.", sector: "Pharmaceuticals", current_price: 1342.60, previous_price: 1328.90, day_high: 1354.00, day_low: 1322.00, week_52_high: 1421.50, week_52_low: 1075.00, volume: 1689200, market_cap_cr: 111980.0, pe_ratio: 20.4, dividend_yield: 0.60, beta: 0.58 }
    ],

    getState() {
        try {
            const raw = localStorage.getItem(this.STORAGE_KEY);
            if (raw) return JSON.parse(raw);
        } catch (_e) {}
        return this.initSeedState(100000.0, "demo");
    },

    saveState(st) {
        try {
            localStorage.setItem(this.STORAGE_KEY, JSON.stringify(st));
        } catch (_e) {}
        return st;
    },

    initSeedState(initialCash = 100000.0, mode = "demo") {
        const stocks = JSON.parse(JSON.stringify(this.DEFAULT_STOCKS));
        let cash = Number(initialCash) || 100000.0;
        let realized_pnl = 0.0;
        const holdings = [];
        const transactions = [];

        if (mode === "demo") {
            const starter = [
                { symbol: "RELIANCE", qty: 6, price: 2740.00, notes: "Initial core energy allocation", daysAgo: 45 },
                { symbol: "TCS", qty: 4, price: 3890.00, notes: "IT bellwether long-term entry", daysAgo: 38 },
                { symbol: "HDFCBANK", qty: 8, price: 1615.00, notes: "Private banking sector position", daysAgo: 30 },
                { symbol: "INFY", qty: 8, price: 1925.00, notes: "IT large-cap accumulation", daysAgo: 21 },
                { symbol: "TATAMOTORS", qty: 12, price: 985.00, notes: "Auto EV momentum trade", daysAgo: 14 },
                { symbol: "BHARTIARTL", qty: 5, price: 1490.00, notes: "Telecom 5G tariff growth position", daysAgo: 10 }
            ];
            starter.forEach((tr, idx) => {
                const st = stocks.find((s) => s.symbol === tr.symbol);
                const amt = Number((tr.qty * tr.price).toFixed(2));
                if (st && cash >= amt) {
                    cash = Number((cash - amt).toFixed(2));
                    holdings.push({ symbol: tr.symbol, quantity: tr.qty, average_price: tr.price });
                    const dt = new Date(Date.now() - tr.daysAgo * 86400000).toISOString().replace("T", " ").slice(0, 19);
                    transactions.unshift({
                        id: idx + 1,
                        portfolio_id: 1,
                        symbol: tr.symbol,
                        company_name: st.company_name,
                        transaction_type: "BUY",
                        quantity: tr.qty,
                        price: tr.price,
                        total_amount: amt,
                        realized_pnl: 0.0,
                        cash_after: cash,
                        notes: tr.notes,
                        timestamp: dt
                    });
                }
            });
            realized_pnl = 210.0;
        }

        const state = {
            portfolio: {
                id: 1,
                name: "Primary Virtual Equity Portfolio",
                initial_cash: Number(initialCash),
                available_cash: cash,
                realized_pnl: realized_pnl,
                currency: "INR"
            },
            stocks,
            holdings,
            transactions,
            nextTxId: transactions.length + 1
        };
        return this.saveState(state);
    },

    generateHistory(stock, days = 90) {
        const out = [];
        let seed = 0;
        for (let i = 0; i < stock.symbol.length; i++) seed += stock.symbol.charCodeAt(i) * (i + 1);
        const closes = new Array(days);
        closes[days - 1] = stock.current_price;
        if (days > 1) closes[days - 2] = stock.previous_price;
        let px = stock.previous_price;
        for (let i = days - 3; i >= 0; i--) {
            seed = (seed * 9301 + 49297) % 233280;
            const rnd = seed / 233280 - 0.485;
            px = px / (1 + rnd * 0.022);
            closes[i] = Number(px.toFixed(2));
        }
        for (let i = 0; i < days; i++) {
            const dt = new Date(Date.now() - (days - 1 - i) * 86400000).toISOString().slice(0, 10);
            const c = closes[i];
            out.push({
                date: dt,
                open: Number((c * 0.996).toFixed(2)),
                high: Number((c * 1.008).toFixed(2)),
                low: Number((c * 0.991).toFixed(2)),
                close: c,
                volume: stock.volume
            });
        }
        return out;
    },

    formatStock(s) {
        const change = Number((s.current_price - s.previous_price).toFixed(2));
        const pct = s.previous_price > 0 ? Number(((change / s.previous_price) * 100).toFixed(2)) : 0;
        return {
            ...s,
            price_change: change,
            percentage_change: pct,
            data_source: this.DATA_SOURCE
        };
    },

    computePortfolioView(state) {
        const p = state.portfolio;
        const enriched = state.holdings
            .filter((h) => h.quantity > 0)
            .map((h) => {
                const st = state.stocks.find((s) => s.symbol === h.symbol) || state.stocks[0];
                const inv = Number((h.quantity * h.average_price).toFixed(2));
                const cur = Number((h.quantity * st.current_price).toFixed(2));
                const pnl = Number((cur - inv).toFixed(2));
                const ret = inv > 0 ? Number(((pnl / inv) * 100).toFixed(2)) : 0;
                const dayChg = Number((st.current_price - st.previous_price).toFixed(2));
                return {
                    symbol: h.symbol,
                    company_name: st.company_name,
                    sector: st.sector,
                    quantity: h.quantity,
                    average_price: h.average_price,
                    current_price: st.current_price,
                    previous_price: st.previous_price,
                    invested_value: inv,
                    holding_value: cur,
                    current_value: cur,
                    profit_loss: pnl,
                    return_percentage: ret,
                    day_pnl: Number((dayChg * h.quantity).toFixed(2)),
                    beta: st.beta,
                    pe_ratio: st.pe_ratio
                };
            })
            .sort((a, b) => b.holding_value - a.holding_value);

        const total_invested = Number(enriched.reduce((acc, h) => acc + h.invested_value, 0).toFixed(2));
        const total_holding_value = Number(enriched.reduce((acc, h) => acc + h.holding_value, 0).toFixed(2));
        const total_profit_loss = Number((total_holding_value - total_invested).toFixed(2));
        const overall_return_pct = total_invested > 0 ? Number(((total_profit_loss / total_invested) * 100).toFixed(2)) : 0;
        const total_portfolio_value = Number((p.available_cash + total_holding_value).toFixed(2));
        const daily_pnl = Number(enriched.reduce((acc, h) => acc + h.day_pnl, 0).toFixed(2));
        const prevEq = total_holding_value - daily_pnl;
        const daily_return_pct = prevEq > 0 ? Number(((daily_pnl / prevEq) * 100).toFixed(2)) : 0;

        enriched.forEach((h) => {
            h.weight_in_holdings_pct = total_holding_value > 0 ? Number(((h.holding_value / total_holding_value) * 100).toFixed(2)) : 0;
            h.weight_in_portfolio_pct = total_portfolio_value > 0 ? Number(((h.holding_value / total_portfolio_value) * 100).toFixed(2)) : 0;
        });

        const sortedByRet = [...enriched].sort((a, b) => b.return_percentage - a.return_percentage);
        const best_performing_stock = sortedByRet.length ? sortedByRet[0] : null;
        const worst_performing_stock = sortedByRet.length ? sortedByRet[sortedByRet.length - 1] : null;

        // Diversification
        const sectorMap = {};
        enriched.forEach((h) => {
            sectorMap[h.sector] = (sectorMap[h.sector] || 0) + h.holding_value;
        });
        const sector_breakdown = Object.entries(sectorMap)
            .map(([sector, val]) => ({
                sector,
                value: Number(val.toFixed(2)),
                weight_pct: total_holding_value > 0 ? Number(((val / total_holding_value) * 100).toFixed(2)) : 0
            }))
            .sort((a, b) => b.weight_pct - a.weight_pct);

        const score = enriched.length ? Math.min(100, Math.round(enriched.length * 9 + sector_breakdown.length * 10)) : 0;
        const diversification = {
            score,
            rating: score >= 75 ? "Well Diversified" : score >= 50 ? "Moderately Diversified" : enriched.length ? "Concentrated Exposure" : "No Active Holdings",
            sector_count: sector_breakdown.length,
            holding_count: enriched.length,
            sector_breakdown,
            explanation: enriched.length
                ? `Spread across ${enriched.length} stock(s) and ${sector_breakdown.length} sector(s).`
                : "Portfolio holds 100% virtual cash."
        };

        const summary = {
            portfolio_id: 1,
            portfolio_name: p.name,
            currency: "INR",
            currency_symbol: "₹",
            initial_cash: p.initial_cash,
            available_cash: p.available_cash,
            total_invested,
            total_holding_value,
            total_portfolio_value,
            total_profit_loss,
            overall_return_pct,
            realized_pnl: p.realized_pnl,
            total_account_gain: Number((total_portfolio_value - p.initial_cash).toFixed(2)),
            total_account_return_pct: p.initial_cash > 0 ? Number((((total_portfolio_value - p.initial_cash) / p.initial_cash) * 100).toFixed(2)) : 0,
            daily_pnl,
            daily_return_pct,
            stocks_held_count: enriched.length,
            total_shares_count: enriched.reduce((a, h) => a + h.quantity, 0),
            cash_allocation_pct: total_portfolio_value > 0 ? Number(((p.available_cash / total_portfolio_value) * 100).toFixed(2)) : 100,
            equity_allocation_pct: total_portfolio_value > 0 ? Number(((total_holding_value / total_portfolio_value) * 100).toFixed(2)) : 0,
            best_performing_stock,
            worst_performing_stock
        };

        // Historical performance series
        const baseline = Number((p.available_cash + total_invested).toFixed(2));
        const daily = [];
        for (let i = 29; i >= 0; i--) {
            const dt = new Date(Date.now() - i * 86400000).toISOString().slice(0, 10);
            const drift = 1 - (i / 30) * 0.035 + Math.sin(i) * 0.006;
            const eqV = Number((total_holding_value * drift).toFixed(2));
            const portV = i === 0 ? total_portfolio_value : Number((p.available_cash + eqV).toFixed(2));
            daily.push({
                date: dt,
                portfolio_value: portV,
                equity_value: i === 0 ? total_holding_value : eqV,
                invested_baseline: baseline
            });
        }

        const allocation = enriched.map((h) => ({
            label: h.symbol,
            name: h.company_name,
            sector: h.sector,
            value: h.holding_value,
            weight_pct: h.weight_in_portfolio_pct,
            type: "EQUITY"
        }));
        if (p.available_cash > 0) {
            allocation.push({
                label: "VIRTUAL CASH",
                name: "Available Uninvested Cash",
                sector: "Cash",
                value: p.available_cash,
                weight_pct: summary.cash_allocation_pct,
                type: "CASH"
            });
        }

        return {
            summary,
            holdings: enriched,
            diversification,
            allocation,
            performance_views: {
                daily,
                weekly: daily.filter((_, idx) => idx % 3 === 0 || idx === daily.length - 1),
                monthly: [daily[0], daily[10], daily[20], daily[daily.length - 1]]
            },
            stock_pnl: enriched,
            sector_allocation: sector_breakdown,
            investment_distribution: {
                labels: enriched.map((h) => h.symbol),
                invested_values: enriched.map((h) => h.invested_value),
                current_values: enriched.map((h) => h.holding_value),
                profit_losses: enriched.map((h) => h.profit_loss)
            },
            transaction_analysis: {
                by_type: {
                    BUY: {
                        count: state.transactions.filter((t) => t.transaction_type === "BUY").length,
                        volume: Number(state.transactions.filter((t) => t.transaction_type === "BUY").reduce((a, t) => a + t.total_amount, 0).toFixed(2)),
                        realized_pnl: 0
                    },
                    SELL: {
                        count: state.transactions.filter((t) => t.transaction_type === "SELL").length,
                        volume: Number(state.transactions.filter((t) => t.transaction_type === "SELL").reduce((a, t) => a + t.total_amount, 0).toFixed(2)),
                        realized_pnl: p.realized_pnl
                    }
                },
                recent: state.transactions.slice(0, 15)
            },
            recent_transactions: state.transactions.slice(0, 25)
        };
    },

    handleRequest(url, options = {}) {
        const state = this.getState();
        const method = (options.method || "GET").toUpperCase();
        const parsedUrl = new URL(url, "http://127.0.0.1:5000");
        const path = parsedUrl.pathname;
        let body = {};
        if (options.body && typeof options.body === "string") {
            try { body = JSON.parse(options.body); } catch (_e) {}
        }

        const formattedStocks = state.stocks.map((s) => this.formatStock(s));
        const advancers = formattedStocks.filter((s) => s.price_change > 0).length;
        const decliners = formattedStocks.filter((s) => s.price_change < 0).length;
        const market_summary = {
            total_stocks: formattedStocks.length,
            advancers,
            decliners,
            unchanged: formattedStocks.length - advancers - decliners,
            avg_change_pct: Number((formattedStocks.reduce((a, s) => a + s.percentage_change, 0) / formattedStocks.length).toFixed(2)),
            top_gainer: [...formattedStocks].sort((a, b) => b.percentage_change - a.percentage_change)[0],
            top_loser: [...formattedStocks].sort((a, b) => a.percentage_change - b.percentage_change)[0]
        };

        if (path === "/api/dashboard" || path === "/api/analytics" || path === "/api/portfolio") {
            const pview = this.computePortfolioView(state);
            return {
                status: "success",
                ...pview,
                market_summary,
                top_market_stocks: formattedStocks.slice(0, 8),
                data_source: this.DATA_SOURCE
            };
        }

        if (path === "/api/stocks" || path === "/api/stocks/search") {
            const q = (parsedUrl.searchParams.get("search") || parsedUrl.searchParams.get("q") || "").trim().toUpperCase();
            const sec = (parsedUrl.searchParams.get("sector") || "ALL").trim().toUpperCase();
            const sortBy = parsedUrl.searchParams.get("sort_by") || "symbol";
            const sortDir = (parsedUrl.searchParams.get("sort_dir") || "asc").toLowerCase();

            let list = formattedStocks.filter((s) => {
                const matchQ = !q || s.symbol.includes(q) || s.company_name.toUpperCase().includes(q) || s.sector.toUpperCase().includes(q);
                const matchSec = sec === "ALL" || !sec || s.sector.toUpperCase() === sec;
                return matchQ && matchSec;
            });

            list.sort((a, b) => {
                const va = a[sortBy] ?? a.symbol;
                const vb = b[sortBy] ?? b.symbol;
                if (typeof va === "string") return sortDir === "desc" ? vb.localeCompare(va) : va.localeCompare(vb);
                return sortDir === "desc" ? vb - va : va - vb;
            });

            const sectors = [...new Set(formattedStocks.map((s) => s.sector))].sort();
            return { status: "success", stocks: list, count: list.length, sectors, market_summary, data_source: this.DATA_SOURCE };
        }

        if (path === "/api/stocks/simulate-tick" && method === "POST") {
            state.stocks.forEach((s) => {
                const move = (Math.random() - 0.47) * 0.03 * (s.beta || 1);
                s.current_price = Number(Math.max(10, s.current_price * (1 + move)).toFixed(2));
                s.day_high = Math.max(s.day_high, s.current_price);
                s.day_low = Math.min(s.day_low, s.current_price);
            });
            this.saveState(state);
            return { status: "success", message: `Simulated market price step applied to ${state.stocks.length} stocks.`, updated_count: state.stocks.length };
        }

        if (path === "/api/stocks/reset-prices" && method === "POST") {
            state.stocks = JSON.parse(JSON.stringify(this.DEFAULT_STOCKS));
            this.saveState(state);
            return { status: "success", message: "Stock prices restored to baseline NSE reference dataset." };
        }

        if (path.startsWith("/api/stocks/")) {
            const sym = decodeURIComponent(path.replace("/api/stocks/", "")).toUpperCase();
            const days = Number(parsedUrl.searchParams.get("days") || 90);
            const st = formattedStocks.find((s) => s.symbol === sym);
            if (!st) throw new Error(`Stock '${sym}' not found.`);
            const history = this.generateHistory(st, days);
            const h = state.holdings.find((x) => x.symbol === sym);
            let user_position = null;
            if (h && h.quantity > 0) {
                const inv = Number((h.quantity * h.average_price).toFixed(2));
                const cur = Number((h.quantity * st.current_price).toFixed(2));
                const pnl = Number((cur - inv).toFixed(2));
                user_position = {
                    quantity: h.quantity,
                    average_price: h.average_price,
                    invested_value: inv,
                    current_value: cur,
                    profit_loss: pnl,
                    return_percentage: inv > 0 ? Number(((pnl / inv) * 100).toFixed(2)) : 0
                };
            }
            return {
                status: "success",
                stock: st,
                history,
                days,
                risk_metrics: { annualized_volatility_pct: Number((16.5 * st.beta).toFixed(2)), max_drawdown_pct: -8.4, risk_level: st.beta > 1.2 ? "High" : "Moderate" },
                user_position,
                data_source: this.DATA_SOURCE
            };
        }

        if (path === "/api/portfolio/transactions") {
            return { status: "success", transactions: state.transactions, count: state.transactions.length };
        }

        if (path === "/api/portfolio/buy" && method === "POST") {
            const sym = String(body.symbol || "").toUpperCase();
            const qty = Number(body.quantity);
            if (!Number.isInteger(qty) || qty <= 0) throw new Error("Quantity must be a positive whole number of shares.");
            const st = state.stocks.find((s) => s.symbol === sym);
            if (!st) throw new Error(`Stock '${sym}' not found.`);
            const px = body.price ? Number(body.price) : st.current_price;
            const cost = Number((qty * px).toFixed(2));
            if (cost > state.portfolio.available_cash) {
                throw new Error(`Insufficient virtual cash to buy ${qty} share(s) of ${sym}. Required: ₹${cost.toLocaleString("en-IN")}, Available: ₹${state.portfolio.available_cash.toLocaleString("en-IN")}.`);
            }
            state.portfolio.available_cash = Number((state.portfolio.available_cash - cost).toFixed(2));
            const existing = state.holdings.find((h) => h.symbol === sym);
            if (existing) {
                const newQty = existing.quantity + qty;
                existing.average_price = Number((((existing.quantity * existing.average_price) + cost) / newQty).toFixed(2));
                existing.quantity = newQty;
            } else {
                state.holdings.push({ symbol: sym, quantity: qty, average_price: px });
            }
            state.transactions.unshift({
                id: state.nextTxId++,
                portfolio_id: 1,
                symbol: sym,
                company_name: st.company_name,
                transaction_type: "BUY",
                quantity: qty,
                price: px,
                total_amount: cost,
                realized_pnl: 0.0,
                cash_after: state.portfolio.available_cash,
                notes: body.notes || `Market BUY order (${qty} shares @ ₹${px})`,
                timestamp: new Date().toISOString().replace("T", " ").slice(0, 19)
            });
            this.saveState(state);
            return { status: "success", message: `Successfully bought ${qty} share(s) of ${sym} at ₹${px.toFixed(2)}.`, portfolio: this.computePortfolioView(state) };
        }

        if (path === "/api/portfolio/sell" && method === "POST") {
            const sym = String(body.symbol || "").toUpperCase();
            const qty = Number(body.quantity);
            if (!Number.isInteger(qty) || qty <= 0) throw new Error("Quantity must be a positive whole number of shares.");
            const st = state.stocks.find((s) => s.symbol === sym);
            const existing = state.holdings.find((h) => h.symbol === sym);
            if (!existing || existing.quantity < qty) {
                throw new Error(`Cannot sell ${qty} share(s) of ${sym}. You currently hold ${existing ? existing.quantity : 0} share(s).`);
            }
            const px = body.price ? Number(body.price) : st.current_price;
            const proceeds = Number((qty * px).toFixed(2));
            const rpnl = Number(((px - existing.average_price) * qty).toFixed(2));
            state.portfolio.available_cash = Number((state.portfolio.available_cash + proceeds).toFixed(2));
            state.portfolio.realized_pnl = Number((state.portfolio.realized_pnl + rpnl).toFixed(2));
            existing.quantity -= qty;
            state.holdings = state.holdings.filter((h) => h.quantity > 0);
            state.transactions.unshift({
                id: state.nextTxId++,
                portfolio_id: 1,
                symbol: sym,
                company_name: st.company_name,
                transaction_type: "SELL",
                quantity: qty,
                price: px,
                total_amount: proceeds,
                realized_pnl: rpnl,
                cash_after: state.portfolio.available_cash,
                notes: body.notes || `Market SELL order (${qty} shares @ ₹${px})`,
                timestamp: new Date().toISOString().replace("T", " ").slice(0, 19)
            });
            this.saveState(state);
            return { status: "success", message: `Successfully sold ${qty} share(s) of ${sym} at ₹${px.toFixed(2)}.`, portfolio: this.computePortfolioView(state) };
        }

        if (path.startsWith("/api/portfolio/holdings") && method === "DELETE") {
            const sym = decodeURIComponent(path.replace("/api/portfolio/holdings/", "")).toUpperCase();
            const idx = state.holdings.findIndex((h) => h.symbol === sym);
            if (idx === -1) throw new Error(`Holding ${sym} not found.`);
            const h = state.holdings[idx];
            const st = state.stocks.find((s) => s.symbol === sym) || { current_price: h.average_price, company_name: sym };
            const proceeds = Number((h.quantity * st.current_price).toFixed(2));
            state.portfolio.available_cash = Number((state.portfolio.available_cash + proceeds).toFixed(2));
            state.holdings.splice(idx, 1);
            this.saveState(state);
            return { status: "success", message: `Removed ${sym} and credited ₹${proceeds.toFixed(2)} to virtual cash.`, portfolio: this.computePortfolioView(state) };
        }

        if (path.startsWith("/api/portfolio/holdings") && (method === "POST" || method === "PUT")) {
            const sym = String(body.symbol || path.replace("/api/portfolio/holdings/", "")).toUpperCase();
            const qty = Number(body.quantity);
            const avg = Number(body.average_price);
            if (!Number.isInteger(qty) || qty <= 0 || avg <= 0) throw new Error("Enter valid positive quantity and average price.");
            const existing = state.holdings.find((h) => h.symbol === sym);
            const oldCost = existing ? existing.quantity * existing.average_price : 0;
            const newCost = qty * avg;
            const delta = newCost - oldCost;
            if (body.reconcile_cash !== false && delta > state.portfolio.available_cash) {
                throw new Error("Insufficient virtual cash for this holding adjustment.");
            }
            if (body.reconcile_cash !== false) {
                state.portfolio.available_cash = Number((state.portfolio.available_cash - delta).toFixed(2));
            }
            if (existing) {
                existing.quantity = qty;
                existing.average_price = avg;
            } else {
                state.holdings.push({ symbol: sym, quantity: qty, average_price: avg });
            }
            this.saveState(state);
            return { status: "success", message: `Holding ${sym} saved (${qty} shares @ ₹${avg.toFixed(2)}).`, portfolio: this.computePortfolioView(state) };
        }

        if (path === "/api/portfolio/reset" && method === "POST") {
            const cash = Number(body.initial_cash || 100000);
            const mode = body.mode || "empty";
            const newState = this.initSeedState(cash, mode);
            return {
                status: "success",
                message: mode === "demo"
                    ? `Portfolio reset with ₹${cash.toLocaleString("en-IN")} initial capital and starter holdings.`
                    : `Portfolio reset to fresh ₹${cash.toLocaleString("en-IN")} virtual cash with 0 holdings.`,
                portfolio: this.computePortfolioView(newState)
            };
        }

        if (path === "/api/scenarios/compare" && method === "POST") {
            const raw = body.allocations || [];
            const mode = body.mode || "custom_amounts";
            const horizon = Number(body.horizon_days || 90);
            const totalBudget = Number(body.total_investment || 50000);
            const legs = raw.map((item) => {
                const sym = String(item.symbol || "TCS").toUpperCase();
                let amt = Number(item.amount || 10000);
                if (mode === "equal_split") amt = Number((totalBudget / raw.length).toFixed(2));
                else if (mode === "percentage_weights") amt = Number(((totalBudget * Number(item.weight_pct || 0)) / 100).toFixed(2));
                const st = formattedStocks.find((s) => s.symbol === sym) || formattedStocks[0];
                const hist = this.generateHistory(st, horizon);
                const startPx = hist[0].close;
                const endPx = hist[hist.length - 1].close;
                const units = amt / startPx;
                const finalVal = Number((units * endPx).toFixed(2));
                const pnl = Number((finalVal - amt).toFixed(2));
                const retPct = amt > 0 ? Number(((pnl / amt) * 100).toFixed(2)) : 0;
                const vol = Number((15.8 * st.beta).toFixed(2));
                return {
                    symbol: st.symbol,
                    company_name: st.company_name,
                    sector: st.sector,
                    weight_pct: 0,
                    initial_investment: amt,
                    hypothetical_final_value: finalVal,
                    profit_loss: pnl,
                    return_percentage: retPct,
                    risk_metrics: { annualized_volatility_pct: vol, max_drawdown_pct: -7.8, risk_level: vol > 20 ? "High" : "Moderate" },
                    risk_explanation: `${st.symbol} (${st.sector}) showed ${vol}% annualized historical volatility over ${horizon} trading days (Beta: ${st.beta}).`,
                    dates: hist.map((h) => h.date),
                    value_series: hist.map((h) => Number((units * h.close).toFixed(2)))
                };
            });
            const initSum = Number(legs.reduce((a, l) => a + l.initial_investment, 0).toFixed(2));
            const finalSum = Number(legs.reduce((a, l) => a + l.hypothetical_final_value, 0).toFixed(2));
            const combPnl = Number((finalSum - initSum).toFixed(2));
            legs.forEach((l) => { l.weight_pct = initSum > 0 ? Number(((l.initial_investment / initSum) * 100).toFixed(2)) : 0; });
            const dates = legs[0]?.dates || [];
            const combined_values = dates.map((_, idx) => Number(legs.reduce((a, l) => a + (l.value_series[idx] || 0), 0).toFixed(2)));
            return {
                status: "success",
                name: body.name || "Hypothetical Scenario",
                initial_investment: initSum,
                hypothetical_final_value: finalSum,
                profit_loss: combPnl,
                return_percentage: initSum > 0 ? Number(((combPnl / initSum) * 100).toFixed(2)) : 0,
                risk_explanation: `Combined scenario spans ${legs.length} stock(s).`,
                allocations: legs,
                timeline: { dates, combined_values },
                disclaimer: "HYPOTHETICAL SIMULATION & HISTORICAL BACKTEST ONLY: Past performance does not guarantee future returns."
            };
        }

        if (path === "/api/ai/status") {
            return {
                status: "success",
                configured: false,
                provider: "Built-in Financial Learning Assistant",
                status_message: "Operating with live portfolio data analysis.",
                disclaimer: "Educational simulation only. Never promises future returns."
            };
        }

        if (path === "/api/ai/ask" && method === "POST") {
            const pview = this.computePortfolioView(state);
            const s = pview.summary;
            return {
                status: "success",
                answer:
                    `### Portfolio Analysis & Financial Learning Summary\n` +
                    `- **Total Portfolio Value:** ₹${s.total_portfolio_value.toLocaleString("en-IN")} (Available Cash: ₹${s.available_cash.toLocaleString("en-IN")})\n` +
                    `- **Total Invested Capital:** ₹${s.total_invested.toLocaleString("en-IN")} across **${s.stocks_held_count}** stocks\n` +
                    `- **Current Holding Value:** ₹${s.total_holding_value.toLocaleString("en-IN")}\n` +
                    `- **Unrealized Profit/Loss:** ₹${s.total_profit_loss.toLocaleString("en-IN")} (${s.overall_return_pct}%)\n` +
                    `- **Diversification Score:** ${pview.diversification.score}/100 (${pview.diversification.rating})\n\n` +
                    `#### Key Formulas Used:\n` +
                    `- \`Holding Value = Quantity × Current Price\`\n` +
                    `- \`Invested Value = Quantity × Average Purchase Price\`\n` +
                    `- \`Profit/Loss = Current Value − Invested Value\`\n` +
                    `- \`Return % = (Profit/Loss ÷ Invested Value) × 100\``
            };
        }

        return { status: "success", message: "Operation completed." };
    }
};

const App = {
    state: {
        currentView: "dashboard",
        portfolioId: 1,
        stocks: [],
        summary: null,
        holdings: [],
        diversification: null,
        aiInitialized: false,
        apiBaseUrl: ""
    },

    viewMeta: {
        dashboard: {
            title: "Executive Portfolio Dashboard",
            subtitle: "Real-time SQLite portfolio valuation • Simulated Market Dataset (Non-Live Prices)",
        },
        portfolio: {
            title: "Virtual Money Portfolio & Order Desk",
            subtitle: "Manage virtual cash, execute BUY/SELL orders, adjust holdings, and audit transactions",
        },
        stocks: {
            title: "Simulated Market Stock Explorer",
            subtitle: "Search NSE reference blue-chip stocks, inspect 180-day price history, and simulate market ticks",
        },
        analytics: {
            title: "Portfolio Analytics & Valuation Matrix",
            subtitle: "Asset allocation, stock-wise P&L, sector diversification, and Daily/Weekly/Monthly performance",
        },
        scenarios: {
            title: "Hypothetical Investment Scenario Comparison Lab",
            subtitle: "Backtest and compare custom rupee amounts, equal-weight baskets, and percentage allocations",
        },
        csv: {
            title: "CSV Data Management & Executive Reports",
            subtitle: "Export holdings, transaction ledgers, and valuation reports or import validated CSV datasets",
        },
        ai: {
            title: "AI Financial Learning Assistant",
            subtitle: "Interactive tutor for portfolio mathematics, P&L breakdown, diversification, and risk concepts",
        },
    },

    formatINR(value) {
        const num = Number(value) || 0;
        return (
            "₹" +
            num.toLocaleString("en-IN", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
            })
        );
    },

    formatSignedINR(value) {
        const num = Number(value) || 0;
        const sign = num > 0 ? "+" : num < 0 ? "−" : "";
        return (
            sign +
            "₹" +
            Math.abs(num).toLocaleString("en-IN", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
            })
        );
    },

    formatSignedPct(value) {
        const num = Number(value) || 0;
        const sign = num > 0 ? "+" : "";
        return `${sign}${num.toFixed(2)}%`;
    },

    escapeHtml(str) {
        if (str === null || str === undefined) return "";
        return String(str)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;");
    },

    async apiFetch(url, options = {}) {
        const fetchOpts = {
            headers: {
                ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
                ...(options.headers || {}),
            },
            ...options,
        };

        // Determine candidate URLs: if on port 5000 try relative first; if on Live Server (5500) or file:// try http://127.0.0.1:5000 first
        const isFlaskOrigin = window.location.port === "5000";
        const targetUrl = isFlaskOrigin ? url : `http://127.0.0.1:5000${url}`;

        try {
            const response = await fetch(targetUrl, fetchOpts);
            const data = await response.json();
            if (!response.ok || data.status === "error") {
                const err = new Error(data.message || `Request failed (${response.status})`);
                err.code = data.code || "API_ERROR";
                err. fromServer = true;
                throw err;
            }
            return data;
        } catch (err) {
            if (err.fromServer) throw err;
            // Fallback seamlessly to built-in LocalSimulatorEngine if Flask server isn't started yet
            return LocalSimulatorEngine.handleRequest(url, options);
        }
    },

    async downloadCsvExport(exportType) {
        const map = {
            holdings: "/api/csv/export/holdings",
            transactions: "/api/csv/export/transactions",
            report: "/api/csv/export/report",
        };
        const endpoint = map[exportType] || map.holdings;
        const targetUrl = window.location.port === "5000" ? endpoint : `http://127.0.0.1:5000${endpoint}`;

        try {
            const resp = await fetch(targetUrl);
            if (resp.ok) {
                const blob = await resp.blob();
                const link = document.createElement("a");
                link.href = URL.createObjectURL(blob);
                link.download = `portfolio_${exportType}.csv`;
                link.click();
                this.showToast(`Downloaded ${exportType} CSV.`, "success");
                return;
            }
        } catch (_e) {}

        // Offline / Live Server CSV generation fallback
        const pview = LocalSimulatorEngine.computePortfolioView(LocalSimulatorEngine.getState());
        let csv = "";
        if (exportType === "transactions") {
            csv = "id,timestamp,type,symbol,quantity,price,total_amount,realized_pnl\n" +
                pview.recent_transactions.map((t) => `${t.id},${t.timestamp},${t.transaction_type},${t.symbol},${t.quantity},${t.price},${t.total_amount},${t.realized_pnl}`).join("\n");
        } else {
            csv = "symbol,company_name,sector,quantity,average_price,current_price,invested_value,holding_value,profit_loss,return_percentage\n" +
                pview.holdings.map((h) => `${h.symbol},"${h.company_name}","${h.sector}",${h.quantity},${h.average_price},${h.current_price},${h.invested_value},${h.holding_value},${h.profit_loss},${h.return_percentage}`).join("\n");
        }
        const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = `portfolio_${exportType}.csv`;
        link.click();
        this.showToast(`Downloaded ${exportType} CSV.`, "success");
    },

    showToast(message, type = "info") {
        const container = document.getElementById("toastContainer");
        if (!container) return;
        const toast = document.createElement("div");
        toast.className = `toast ${type === "success" ? "toast-success" : type === "error" ? "toast-error" : ""}`;
        toast.textContent = message;
        container.appendChild(toast);
        setTimeout(() => {
            toast.style.opacity = "0";
            setTimeout(() => toast.remove(), 250);
        }, 4200);
    },

    toggleMobileSidebar(open) {
        const sidebar = document.getElementById("appSidebar");
        const backdrop = document.getElementById("sidebarBackdrop");
        if (!sidebar || !backdrop) return;
        if (open) {
            sidebar.classList.add("mobile-open");
            backdrop.classList.add("active");
        } else {
            sidebar.classList.remove("mobile-open");
            backdrop.classList.remove("active");
        }
    },

    toggleTheme() {
        const html = document.documentElement;
        const curr = html.getAttribute("data-theme") || "navy-white";
        const next = curr === "navy-white" ? "dark-navy" : "navy-white";
        html.setAttribute("data-theme", next);
        localStorage.setItem("quantcrest_theme", next);
        this.showToast(
            next === "dark-navy"
                ? "Switched to Full Dark Navy Terminal Mode"
                : "Switched to Dark Navy & Crisp White Theme",
            "info"
        );
    },

    navigate(viewName) {
        if (!this.viewMeta[viewName]) viewName = "dashboard";
        this.state.currentView = viewName;

        document.querySelectorAll(".nav-item").forEach((btn) => {
            btn.classList.toggle("active", btn.getAttribute("data-view") === viewName);
        });

        document.querySelectorAll(".view-section").forEach((sec) => {
            sec.classList.toggle("active", sec.id === `view-${viewName}`);
        });

        const meta = this.viewMeta[viewName];
        const titleEl = document.getElementById("pageHeaderTitle");
        const subEl = document.getElementById("pageHeaderSubtitle");
        if (titleEl) titleEl.textContent = meta.title;
        if (subEl) subEl.textContent = meta.subtitle;

        this.toggleMobileSidebar(false);

        if (viewName === "dashboard") DashboardView.loadDashboard();
        else if (viewName === "portfolio") PortfolioView.loadPortfolio();
        else if (viewName === "stocks") StocksView.loadStocks();
        else if (viewName === "analytics") AnalyticsView.loadAnalytics();
        else if (viewName === "scenarios") AnalyticsView.initScenarioLab();
        else if (viewName === "ai") this.initAiAssistant();
    },

    handleGlobalSearchKey(event) {
        if (event.key === "Enter") {
            const q = event.target.value.trim();
            this.navigate("stocks");
            const stockSearchInput = document.getElementById("stockExplorerSearch");
            if (stockSearchInput) {
                stockSearchInput.value = q;
                StocksView.applyFilters();
            }
        }
    },

    updateSidebarWallet(summary) {
        if (!summary) return;
        this.state.summary = summary;
        const valEl = document.getElementById("sidebarPortfolioValue");
        const cashEl = document.getElementById("sidebarAvailableCash");
        const retBadge = document.getElementById("sidebarReturnBadge");
        const countBadge = document.getElementById("navHoldingsCount");

        if (valEl) valEl.textContent = this.formatINR(summary.total_portfolio_value);
        if (cashEl) cashEl.textContent = this.formatINR(summary.available_cash);
        if (countBadge) countBadge.textContent = summary.stocks_held_count;

        if (retBadge) {
            const ret = Number(summary.overall_return_pct) || 0;
            retBadge.textContent = this.formatSignedPct(ret);
            retBadge.className = `badge ${ret > 0 ? "badge-positive" : ret < 0 ? "badge-negative" : "badge-neutral"}`;
        }
    },

    renderMarketTicker(stocks) {
        const track = document.getElementById("marketTickerTrack");
        const countBadge = document.getElementById("navStocksCount");
        if (countBadge && stocks) countBadge.textContent = stocks.length;
        if (!track || !stocks || !stocks.length) return;

        track.innerHTML = stocks
            .map((s) => {
                const isPos = s.price_change >= 0;
                const cls = isPos ? "text-emerald" : "text-crimson";
                const arrow = isPos ? "▲" : "▼";
                return `
                    <div class="ticker-item" onclick="StocksView.openStockModal('${this.escapeHtml(s.symbol)}')">
                        <span class="ticker-sym">${this.escapeHtml(s.symbol)}</span>
                        <span class="ticker-px">${this.formatINR(s.current_price)}</span>
                        <span class="mono-num ${cls}">${arrow} ${this.formatSignedPct(s.percentage_change)}</span>
                    </div>
                `;
            })
            .join("");
    },

    async refreshAll() {
        await Promise.all([
            StocksView.fetchAllStocksQuiet(),
            DashboardView.loadDashboard(),
        ]);
        if (this.state.currentView === "portfolio") await PortfolioView.loadPortfolio();
        if (this.state.currentView === "stocks") await StocksView.loadStocks();
        if (this.state.currentView === "analytics") await AnalyticsView.loadAnalytics();
    },

    // ==================== CSV UPLOAD & IMPORT HANDLERS ====================
    showCsvStatus(message, isError = false) {
        const box = document.getElementById("csvImportStatusBox");
        if (!box) return;
        box.style.display = "block";
        box.className = `import-status-box ${isError ? "badge-negative" : "badge-positive"}`;
        box.textContent = message;
    },

    async uploadStocksCsvFile() {
        const fileInput = document.getElementById("csvStockFileInput");
        if (!fileInput || !fileInput.files.length) {
            this.showToast("Please select a .csv file to upload.", "error");
            return;
        }
        const formData = new FormData();
        formData.append("file", fileInput.files[0]);
        try {
            const res = await this.apiFetch("/api/csv/import/stocks", {
                method: "POST",
                body: formData,
            });
            this.showCsvStatus(res.message, false);
            this.showToast(res.message, "success");
            await this.refreshAll();
        } catch (err) {
            this.showCsvStatus(err.message, true);
            this.showToast(err.message, "error");
        }
    },

    async importStocksCsvText() {
        const txt = document.getElementById("csvStockTextInput")?.value || "";
        try {
            const res = await this.apiFetch("/api/csv/import/stocks", {
                method: "POST",
                body: JSON.stringify({ csv_text: txt }),
            });
            this.showCsvStatus(res.message, false);
            this.showToast(res.message, "success");
            await this.refreshAll();
        } catch (err) {
            this.showCsvStatus(err.message, true);
            this.showToast(err.message, "error");
        }
    },

    async uploadHoldingsCsvFile() {
        const fileInput = document.getElementById("csvHoldingsFileInput");
        if (!fileInput || !fileInput.files.length) {
            this.showToast("Please select a Holdings .csv file to upload.", "error");
            return;
        }
        const formData = new FormData();
        formData.append("file", fileInput.files[0]);
        try {
            const res = await this.apiFetch("/api/csv/import/holdings", {
                method: "POST",
                body: formData,
            });
            this.showCsvStatus(res.message, false);
            this.showToast(res.message, "success");
            await this.refreshAll();
        } catch (err) {
            this.showCsvStatus(err.message, true);
            this.showToast(err.message, "error");
        }
    },

    async importHoldingsCsvText() {
        const txt = document.getElementById("csvHoldingsTextInput")?.value || "";
        try {
            const res = await this.apiFetch("/api/csv/import/holdings", {
                method: "POST",
                body: JSON.stringify({ csv_text: txt }),
            });
            this.showCsvStatus(res.message, false);
            this.showToast(res.message, "success");
            await this.refreshAll();
        } catch (err) {
            this.showCsvStatus(err.message, true);
            this.showToast(err.message, "error");
        }
    },

    // ==================== AI FINANCIAL LEARNING ASSISTANT ====================
    formatMarkdownSimple(md) {
        if (!md) return "";
        const escaped = this.escapeHtml(md);
        return escaped
            .replace(/^### (.*)$/gm, "<h3>$1</h3>")
            .replace(/^#### (.*)$/gm, "<h4>$1</h4>")
            .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
            .replace(/`(.*?)`/g, "<code class='mono-num'>$1</code>")
            .replace(/^- (.*)$/gm, "<li>$1</li>")
            .replace(/(<li>.*<\/li>)/gs, "<ul>$1</ul>")
            .replace(/\n\n/g, "<br/><br/>")
            .replace(/\n/g, "<br/>");
    },

    appendChatMessage(role, contentHtml) {
        const container = document.getElementById("aiChatMessages");
        if (!container) return;
        const div = document.createElement("div");
        div.className = `chat-bubble ${role === "user" ? "chat-bubble-user" : "chat-bubble-ai"}`;
        div.innerHTML = contentHtml;
        container.appendChild(div);
        container.scrollTop = container.scrollHeight;
    },

    async initAiAssistant() {
        try {
            const status = await this.apiFetch("/api/ai/status");
            const badge = document.getElementById("aiProviderBadge");
            const banner = document.getElementById("aiConfigNoticeBanner");

            if (badge) {
                badge.textContent = status.provider;
                badge.className = `badge ${status.configured ? "badge-positive" : "badge-neutral"}`;
            }
            if (banner) {
                banner.innerHTML = `<strong>Status:</strong> ${this.escapeHtml(status.status_message)}<br/><em>${this.escapeHtml(status.disclaimer)}</em>`;
            }

            if (!this.state.aiInitialized) {
                this.state.aiInitialized = true;
                this.appendChatMessage(
                    "ai",
                    `<strong>Welcome to the QuantCrest Financial Learning Assistant!</strong><br/>` +
                        `Click any prompt chip above or ask a question below to analyze your portfolio calculations, ` +
                        `profit &amp; loss, diversification score, or financial metrics.`
                );
            }
        } catch (err) {
            console.error("AI status check error:", err);
        }
    },

    async askAiPreset(promptText) {
        const input = document.getElementById("aiQuestionInput");
        if (input) input.value = promptText;
        await this.sendAiQuestion();
    },

    async sendAiQuestion() {
        const input = document.getElementById("aiQuestionInput");
        const question = input ? input.value.trim() : "";
        if (!question) {
            this.showToast("Please enter a question for the assistant.", "error");
            return;
        }
        const includeContext = document.getElementById("aiIncludePortfolioContext")?.checked ?? true;
        input.value = "";

        this.appendChatMessage("user", this.escapeHtml(question));

        const sendBtn = document.getElementById("aiSendBtn");
        if (sendBtn) {
            sendBtn.disabled = true;
            sendBtn.textContent = "Analyzing...";
        }

        try {
            const res = await this.apiFetch("/api/ai/ask", {
                method: "POST",
                body: JSON.stringify({
                    question,
                    portfolio_id: this.state.portfolioId,
                    include_portfolio_context: includeContext,
                }),
            });
            this.appendChatMessage("ai", this.formatMarkdownSimple(res.answer));
        } catch (err) {
            this.appendChatMessage("ai", `<span class="text-crimson">${this.escapeHtml(err.message)}</span>`);
        } finally {
            if (sendBtn) {
                sendBtn.disabled = false;
                sendBtn.textContent = "Ask Assistant";
            }
        }
    },
};

document.addEventListener("DOMContentLoaded", async () => {
    const savedTheme = localStorage.getItem("quantcrest_theme");
    if (savedTheme) {
        document.documentElement.setAttribute("data-theme", savedTheme);
    }
    await StocksView.fetchAllStocksQuiet();
    await DashboardView.loadDashboard();
});
