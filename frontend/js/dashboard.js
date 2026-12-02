/**
 * dashboard.js - Main Dashboard Controller.
 * Connects to /api/dashboard to display live SQLite calculated metrics,
 * Best/Worst performing holdings, performance charts, and recent transactions.
 */

const DashboardView = {
    performanceChart: null,
    allocationChart: null,
    cachedPerformanceViews: null,
    currentPeriod: "daily",

    async loadDashboard() {
        try {
            const data = await App.apiFetch(`/api/dashboard?portfolio_id=${App.state.portfolioId}`);
            const s = data.summary;
            const d = data.diversification;
            App.state.summary = s;
            App.state.holdings = data.holdings || [];
            App.state.diversification = d;
            this.cachedPerformanceViews = data.performance_views;

            App.updateSidebarWallet(s);
            this.renderKPIs(s, d);
            this.renderBestWorstMovers(s, data.market_summary);
            this.renderPerformanceChart(this.currentPeriod);
            this.renderAllocationChart(data.allocation || []);
            this.renderHoldingsSnapshot(data.holdings || []);
            this.renderRecentTransactions(data.recent_transactions || []);
        } catch (err) {
            App.showToast(`Dashboard error: ${err.message}`, "error");
        }
    },

    renderKPIs(s, d) {
        const setEl = (id, text, cls = null) => {
            const el = document.getElementById(id);
            if (!el) return;
            el.textContent = text;
            if (cls !== null) el.className = cls;
        };

        setEl("dashTotalPortfolioValue", App.formatINR(s.total_portfolio_value));
        setEl("dashInitialCashLabel", `Initial: ${App.formatINR(s.initial_cash)}`);

        const acctGain = Number(s.total_account_gain) || 0;
        const acctRet = Number(s.total_account_return_pct) || 0;
        setEl(
            "dashAccountGainBadge",
            `${App.formatSignedINR(acctGain)} (${App.formatSignedPct(acctRet)})`,
            `badge ${acctGain > 0 ? "badge-positive" : acctGain < 0 ? "badge-negative" : "badge-neutral"}`
        );

        setEl("dashTotalInvested", App.formatINR(s.total_invested));
        setEl("dashHoldingValueSub", `Current Equity Value: ${App.formatINR(s.total_holding_value)}`);

        setEl("dashAvailableCash", App.formatINR(s.available_cash));
        setEl("dashCashWeightSub", `${s.cash_allocation_pct.toFixed(1)}% of portfolio`);

        const pnl = Number(s.total_profit_loss) || 0;
        const retPct = Number(s.overall_return_pct) || 0;
        setEl(
            "dashTotalPnL",
            App.formatSignedINR(pnl),
            `kpi-value mono-num ${pnl > 0 ? "text-emerald" : pnl < 0 ? "text-crimson" : ""}`
        );
        setEl(
            "dashOverallReturnBadge",
            `${App.formatSignedPct(retPct)} Return`,
            `badge ${retPct > 0 ? "badge-positive" : retPct < 0 ? "badge-negative" : "badge-neutral"}`
        );
        setEl("dashRealizedPnLSub", `Realized: ${App.formatSignedINR(s.realized_pnl)}`);

        const dayPnl = Number(s.daily_pnl) || 0;
        const dayRet = Number(s.daily_return_pct) || 0;
        setEl(
            "dashDailyPnL",
            App.formatSignedINR(dayPnl),
            `kpi-value mono-num ${dayPnl > 0 ? "text-emerald" : dayPnl < 0 ? "text-crimson" : ""}`
        );
        setEl(
            "dashDailyReturnBadge",
            `${App.formatSignedPct(dayRet)} Today`,
            `badge ${dayRet > 0 ? "badge-positive" : dayRet < 0 ? "badge-negative" : "badge-neutral"}`
        );

        setEl("dashStocksHeldCount", String(s.stocks_held_count));
        setEl("dashTotalSharesSub", `${s.total_shares_count} Total Shares`);
        if (d) {
            setEl(
                "dashDiversificationBadge",
                `Score: ${d.score}/100`,
                `badge ${d.score >= 70 ? "badge-positive" : d.score >= 45 ? "badge-neutral" : "badge-negative"}`
            );
        }
    },

    renderBestWorstMovers(s, marketSummary) {
        const bestBox = document.getElementById("dashBestStockContent");
        const bestBadge = document.getElementById("dashBestReturnBadge");
        const worstBox = document.getElementById("dashWorstStockContent");
        const worstBadge = document.getElementById("dashWorstReturnBadge");

        const best = s.best_performing_stock;
        const worst = s.worst_performing_stock;

        if (best && bestBox) {
            if (bestBadge) {
                bestBadge.textContent = App.formatSignedPct(best.return_percentage);
                bestBadge.className = `badge ${best.return_percentage >= 0 ? "badge-positive" : "badge-negative"}`;
            }
            bestBox.innerHTML = `
                <div>
                    <div class="mover-sym" style="cursor:pointer" onclick="StocksView.openStockModal('${App.escapeHtml(best.symbol)}')">
                        ${App.escapeHtml(best.symbol)}
                    </div>
                    <div class="mover-name">${App.escapeHtml(best.company_name)} • ${best.quantity} shares</div>
                </div>
                <div class="mover-stats">
                    <div class="mono-num ${best.profit_loss >= 0 ? "text-emerald" : "text-crimson"}">
                        ${App.formatSignedINR(best.profit_loss)}
                    </div>
                    <div class="kpi-meta">Curr: ${App.formatINR(best.current_price)} | Avg: ${App.formatINR(best.average_price)}</div>
                </div>
            `;
        } else if (bestBox) {
            if (bestBadge) bestBadge.textContent = "No Holdings";
            const tg = marketSummary?.top_gainer;
            bestBox.innerHTML = `<div class="text-muted">No active stock holdings yet. ${
                tg ? `Top market mover: <strong>${tg.symbol} (${App.formatSignedPct(tg.percentage_change)})</strong>` : ""
            }</div>`;
        }

        if (worst && worstBox) {
            if (worstBadge) {
                worstBadge.textContent = App.formatSignedPct(worst.return_percentage);
                worstBadge.className = `badge ${worst.return_percentage >= 0 ? "badge-positive" : "badge-negative"}`;
            }
            worstBox.innerHTML = `
                <div>
                    <div class="mover-sym" style="cursor:pointer" onclick="StocksView.openStockModal('${App.escapeHtml(worst.symbol)}')">
                        ${App.escapeHtml(worst.symbol)}
                    </div>
                    <div class="mover-name">${App.escapeHtml(worst.company_name)} • ${worst.quantity} shares</div>
                </div>
                <div class="mover-stats">
                    <div class="mono-num ${worst.profit_loss >= 0 ? "text-emerald" : "text-crimson"}">
                        ${App.formatSignedINR(worst.profit_loss)}
                    </div>
                    <div class="kpi-meta">Curr: ${App.formatINR(worst.current_price)} | Avg: ${App.formatINR(worst.average_price)}</div>
                </div>
            `;
        } else if (worstBox) {
            if (worstBadge) worstBadge.textContent = "No Holdings";
            worstBox.innerHTML = `<div class="text-muted">Buy stocks to track lagging positions.</div>`;
        }
    },

    switchPerformancePeriod(period, btnEl) {
        this.currentPeriod = period;
        if (btnEl && btnEl.parentElement) {
            btnEl.parentElement.querySelectorAll(".seg-btn").forEach((b) => b.classList.remove("active"));
            btnEl.classList.add("active");
        }
        this.renderPerformanceChart(period);
    },

    renderPerformanceChart(period = "daily") {
        const canvas = document.getElementById("dashPerformanceChart");
        if (!canvas || !this.cachedPerformanceViews) return;

        const series = this.cachedPerformanceViews[period] || this.cachedPerformanceViews.daily || [];
        const labels = series.map((pt) => pt.date);
        const portValues = series.map((pt) => pt.portfolio_value);
        const baselineValues = series.map((pt) => pt.invested_baseline);

        if (this.performanceChart) {
            this.performanceChart.destroy();
        }

        const isPositive =
            portValues.length > 0 &&
            portValues[portValues.length - 1] >= (baselineValues[baselineValues.length - 1] || 0);
        const lineColor = isPositive ? "#10b981" : "#ef4444";
        const fillColor = isPositive ? "rgba(16, 185, 129, 0.14)" : "rgba(239, 68, 68, 0.14)";

        this.performanceChart = new Chart(canvas, {
            type: "line",
            data: {
                labels,
                datasets: [
                    {
                        label: "Total Portfolio Value (₹)",
                        data: portValues,
                        borderColor: lineColor,
                        backgroundColor: fillColor,
                        borderWidth: 2.5,
                        fill: true,
                        tension: 0.28,
                        pointRadius: 2,
                    },
                    {
                        label: "Cost Basis + Cash Baseline (₹)",
                        data: baselineValues,
                        borderColor: "#64748b",
                        borderDash: [5, 5],
                        borderWidth: 1.5,
                        fill: false,
                        pointRadius: 0,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: { mode: "index", intersect: false },
                plugins: {
                    legend: { position: "top" },
                },
                scales: {
                    y: {
                        ticks: {
                            callback: (val) => "₹" + Number(val).toLocaleString("en-IN"),
                        },
                    },
                },
            },
        });
    },

    renderAllocationChart(allocationItems) {
        const canvas = document.getElementById("dashAllocationChart");
        if (!canvas) return;

        if (this.allocationChart) {
            this.allocationChart.destroy();
        }

        const labels = allocationItems.map((a) => `${a.label} (${a.weight_pct}%)`);
        const values = allocationItems.map((a) => a.value);
        const palette = [
            "#1d4ed8",
            "#10b981",
            "#f59e0b",
            "#8b5cf6",
            "#ec4899",
            "#06b6d4",
            "#64748b",
            "#0f172a",
        ];

        this.allocationChart = new Chart(canvas, {
            type: "doughnut",
            data: {
                labels,
                datasets: [
                    {
                        data: values,
                        backgroundColor: palette.slice(0, values.length),
                        borderWidth: 2,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "62%",
                plugins: {
                    legend: {
                        position: "right",
                        labels: { boxWidth: 12, font: { size: 11 } },
                    },
                },
            },
        });
    },

    renderHoldingsSnapshot(holdings) {
        const tbody = document.getElementById("dashHoldingsTableBody");
        if (!tbody) return;

        if (!holdings.length) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="7" class="text-muted" style="text-align:center; padding:24px;">
                        No active holdings in portfolio. Use the Quick Trade Desk or click "+ Buy / Sell Stock" to invest your virtual cash.
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = holdings
            .map((h) => {
                const isPos = h.profit_loss >= 0;
                const pnlCls = isPos ? "text-emerald" : "text-crimson";
                return `
                    <tr>
                        <td>
                            <strong style="cursor:pointer;color:var(--accent-primary)" onclick="StocksView.openStockModal('${App.escapeHtml(h.symbol)}')">
                                ${App.escapeHtml(h.symbol)}
                            </strong>
                            <div class="kpi-meta">${App.escapeHtml(h.company_name)}</div>
                        </td>
                        <td class="text-right mono-num">${h.quantity}</td>
                        <td class="text-right mono-num">${App.formatINR(h.average_price)}</td>
                        <td class="text-right mono-num">${App.formatINR(h.current_price)}</td>
                        <td class="text-right mono-num"><strong>${App.formatINR(h.holding_value)}</strong></td>
                        <td class="text-right mono-num ${pnlCls}">
                            ${App.formatSignedINR(h.profit_loss)}
                            <div class="kpi-meta ${pnlCls}">(${App.formatSignedPct(h.return_percentage)})</div>
                        </td>
                        <td class="text-right">
                            <button class="btn btn-emerald btn-xs" onclick="PortfolioView.openOrderModal('BUY', '${App.escapeHtml(h.symbol)}')">Buy</button>
                            <button class="btn btn-crimson btn-xs" onclick="PortfolioView.openOrderModal('SELL', '${App.escapeHtml(h.symbol)}')">Sell</button>
                        </td>
                    </tr>
                `;
            })
            .join("");
    },

    renderRecentTransactions(transactions) {
        const tbody = document.getElementById("dashTransactionsTableBody");
        if (!tbody) return;

        if (!transactions.length) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="6" class="text-muted" style="text-align:center; padding:24px;">
                        No transactions recorded yet.
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = transactions
            .slice(0, 8)
            .map((t) => {
                const isBuy = t.transaction_type === "BUY" || t.transaction_type === "ADD";
                const badgeCls = isBuy ? "badge-positive" : "badge-negative";
                return `
                    <tr>
                        <td class="kpi-meta mono-num">${App.escapeHtml(String(t.timestamp).slice(0, 16))}</td>
                        <td><span class="badge ${badgeCls}">${App.escapeHtml(t.transaction_type)}</span></td>
                        <td><strong>${App.escapeHtml(t.symbol)}</strong></td>
                        <td class="text-right mono-num">${t.quantity}</td>
                        <td class="text-right mono-num">${App.formatINR(t.price)}</td>
                        <td class="text-right mono-num"><strong>${App.formatINR(t.total_amount)}</strong></td>
                    </tr>
                `;
            })
            .join("");
    },

    async submitQuickTrade(orderType) {
        const symSelect = document.getElementById("quickTradeSymbol");
        const qtyInput = document.getElementById("quickTradeQty");
        const symbol = symSelect ? symSelect.value : "";
        const quantity = qtyInput ? Number(qtyInput.value) : 0;

        if (!symbol) {
            App.showToast("Please select a stock symbol.", "error");
            return;
        }
        if (!Number.isInteger(quantity) || quantity <= 0) {
            App.showToast("Quantity must be a positive whole number of shares.", "error");
            return;
        }

        const endpoint = orderType === "SELL" ? "/api/portfolio/sell" : "/api/portfolio/buy";
        try {
            const res = await App.apiFetch(endpoint, {
                method: "POST",
                body: JSON.stringify({
                    portfolio_id: App.state.portfolioId,
                    symbol,
                    quantity,
                    notes: `Dashboard Quick ${orderType}`,
                }),
            });
            App.showToast(res.message, "success");
            await App.refreshAll();
        } catch (err) {
            App.showToast(err.message, "error");
        }
    },
};
