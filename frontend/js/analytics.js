/**
 * analytics.js - Portfolio Analytics & Investment Scenario Comparison Lab Controller.
 * Connects to /api/analytics and /api/scenarios/compare.
 */

const AnalyticsView = {
    historyChart: null,
    sectorChart: null,
    stockPnlChart: null,
    distributionChart: null,
    scenarioChart: null,
    cachedAnalytics: null,
    scenarioInitialized: false,

    async loadAnalytics() {
        try {
            const data = await App.apiFetch(`/api/analytics?portfolio_id=${App.state.portfolioId}`);
            this.cachedAnalytics = data;

            App.updateSidebarWallet(data.summary);
            this.renderHistoryChart("daily");
            this.renderSectorChart(data.sector_allocation || [], data.diversification);
            this.renderStockPnlChart(data.stock_pnl || []);
            this.renderDistributionChart(data.investment_distribution || {});
            this.renderPnlMatrixTable(data.stock_pnl || []);
            this.renderTransactionAnalysis(data.transaction_analysis || {});
        } catch (err) {
            App.showToast(`Analytics error: ${err.message}`, "error");
        }
    },

    switchPerfView(period, btnEl) {
        if (btnEl && btnEl.parentElement) {
            btnEl.parentElement.querySelectorAll(".seg-btn").forEach((b) => b.classList.remove("active"));
            btnEl.classList.add("active");
        }
        this.renderHistoryChart(period);
    },

    renderHistoryChart(period = "daily") {
        const canvas = document.getElementById("analyticsHistoryChart");
        if (!canvas || !this.cachedAnalytics) return;

        const views = this.cachedAnalytics.performance_views || {};
        const series = views[period] || views.daily || [];

        if (this.historyChart) this.historyChart.destroy();

        const labels = series.map((pt) => pt.date);
        const portVals = series.map((pt) => pt.portfolio_value);
        const eqVals = series.map((pt) => pt.equity_value);
        const baseVals = series.map((pt) => pt.invested_baseline);

        this.historyChart = new Chart(canvas, {
            type: "line",
            data: {
                labels,
                datasets: [
                    {
                        label: "Total Portfolio Value (₹)",
                        data: portVals,
                        borderColor: "#1d4ed8",
                        backgroundColor: "rgba(29, 78, 216, 0.12)",
                        borderWidth: 2.5,
                        fill: true,
                        tension: 0.25,
                    },
                    {
                        label: "Cost Basis + Cash Baseline (₹)",
                        data: baseVals,
                        borderColor: "#64748b",
                        borderDash: [5, 5],
                        borderWidth: 1.5,
                        fill: false,
                        pointRadius: 0,
                    },
                    {
                        label: "Active Equity Value (₹)",
                        data: eqVals,
                        borderColor: "#10b981",
                        borderWidth: 1.8,
                        fill: false,
                        tension: 0.25,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: { mode: "index", intersect: false },
                scales: {
                    y: {
                        ticks: {
                            callback: (v) => "₹" + Number(v).toLocaleString("en-IN"),
                        },
                    },
                },
            },
        });
    },

    renderSectorChart(sectors, diversification) {
        const canvas = document.getElementById("analyticsSectorChart");
        const scoreBadge = document.getElementById("analyticsDivScoreBadge");
        const subEl = document.getElementById("analyticsDiversificationSub");

        if (diversification) {
            if (scoreBadge) {
                scoreBadge.textContent = `${diversification.score}/100 • ${diversification.rating}`;
                scoreBadge.className = `badge ${
                    diversification.score >= 70 ? "badge-positive" : diversification.score >= 45 ? "badge-neutral" : "badge-negative"
                }`;
            }
            if (subEl) subEl.textContent = diversification.explanation;
        }

        if (!canvas) return;
        if (this.sectorChart) this.sectorChart.destroy();

        const labels = sectors.map((s) => `${s.sector} (${s.weight_pct}%)`);
        const values = sectors.map((s) => s.value);
        const colors = ["#1e40af", "#059669", "#d97706", "#7c3aed", "#db2777", "#0891b2", "#475569"];

        this.sectorChart = new Chart(canvas, {
            type: "doughnut",
            data: {
                labels: labels.length ? labels : ["100% Cash (No Sector Exposure)"],
                datasets: [
                    {
                        data: values.length ? values : [1],
                        backgroundColor: values.length ? colors.slice(0, values.length) : ["#cbd5e1"],
                        borderWidth: 2,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "58%",
                plugins: {
                    legend: { position: "bottom" },
                },
            },
        });
    },

    renderStockPnlChart(stockPnl) {
        const canvas = document.getElementById("analyticsStockPnlChart");
        if (!canvas) return;
        if (this.stockPnlChart) this.stockPnlChart.destroy();

        const labels = stockPnl.map((s) => s.symbol);
        const pnlVals = stockPnl.map((s) => s.profit_loss);
        const colors = pnlVals.map((v) => (v >= 0 ? "#10b981" : "#ef4444"));

        this.stockPnlChart = new Chart(canvas, {
            type: "bar",
            data: {
                labels,
                datasets: [
                    {
                        label: "Unrealized Profit / Loss (₹)",
                        data: pnlVals,
                        backgroundColor: colors,
                        borderRadius: 6,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        ticks: {
                            callback: (v) => "₹" + Number(v).toLocaleString("en-IN"),
                        },
                    },
                },
            },
        });
    },

    renderDistributionChart(dist) {
        const canvas = document.getElementById("analyticsDistributionChart");
        if (!canvas) return;
        if (this.distributionChart) this.distributionChart.destroy();

        this.distributionChart = new Chart(canvas, {
            type: "bar",
            data: {
                labels: dist.labels || [],
                datasets: [
                    {
                        label: "Invested Value (₹)",
                        data: dist.invested_values || [],
                        backgroundColor: "#64748b",
                        borderRadius: 5,
                    },
                    {
                        label: "Current Holding Value (₹)",
                        data: dist.current_values || [],
                        backgroundColor: "#1d4ed8",
                        borderRadius: 5,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        ticks: {
                            callback: (v) => "₹" + Number(v).toLocaleString("en-IN"),
                        },
                    },
                },
            },
        });
    },

    renderPnlMatrixTable(stockPnl) {
        const tbody = document.getElementById("analyticsPnlTableBody");
        if (!tbody) return;

        if (!stockPnl.length) {
            tbody.innerHTML = `<tr><td colspan="6" class="text-muted" style="text-align:center;padding:20px;">No holdings to analyze.</td></tr>`;
            return;
        }

        tbody.innerHTML = stockPnl
            .map((h) => {
                const isPos = h.profit_loss >= 0;
                const cls = isPos ? "text-emerald" : "text-crimson";
                const badgeCls = isPos ? "badge-positive" : "badge-negative";
                return `
                    <tr>
                        <td><strong>${App.escapeHtml(h.symbol)}</strong> <span class="kpi-meta">(${h.quantity} sh)</span></td>
                        <td><span class="badge badge-neutral">${App.escapeHtml(h.sector)}</span></td>
                        <td class="text-right mono-num">${App.formatINR(h.invested_value)}</td>
                        <td class="text-right mono-num"><strong>${App.formatINR(h.current_value)}</strong></td>
                        <td class="text-right mono-num ${cls}">${App.formatSignedINR(h.profit_loss)}</td>
                        <td class="text-right"><span class="badge ${badgeCls}">${App.formatSignedPct(h.return_percentage)}</span></td>
                    </tr>
                `;
            })
            .join("");
    },

    renderTransactionAnalysis(txAnalysis) {
        const box = document.getElementById("analyticsTransactionBreakdown");
        if (!box) return;

        const byType = txAnalysis.by_type || {};
        const types = Object.keys(byType);

        if (!types.length) {
            box.innerHTML = `<p class="text-muted">No transaction history recorded for this portfolio.</p>`;
            return;
        }

        const rowsHtml = types
            .map((t) => {
                const info = byType[t];
                const rpnl = Number(info.realized_pnl) || 0;
                return `
                    <tr>
                        <td><span class="badge badge-neutral">${App.escapeHtml(t)}</span></td>
                        <td class="text-right mono-num"><strong>${info.count}</strong></td>
                        <td class="text-right mono-num">${App.formatINR(info.volume)}</td>
                        <td class="text-right mono-num ${rpnl >= 0 ? "text-emerald" : "text-crimson"}">
                            ${rpnl !== 0 ? App.formatSignedINR(rpnl) : "—"}
                        </td>
                    </tr>
                `;
            })
            .join("");

        box.innerHTML = `
            <table class="data-table">
                <thead>
                    <tr>
                        <th>Order Type</th>
                        <th class="text-right">Trade Count</th>
                        <th class="text-right">Gross Volume (₹)</th>
                        <th class="text-right">Realized P&amp;L</th>
                    </tr>
                </thead>
                <tbody>${rowsHtml}</tbody>
            </table>
        `;
    },

    // ==================== INVESTMENT SCENARIO COMPARISON LAB ====================
    async initScenarioLab() {
        if (!this.scenarioInitialized) {
            this.scenarioInitialized = true;
            this.loadScenarioPreset("ab_custom");
        }
    },

    onScenarioModeChange() {
        const mode = document.getElementById("scenarioModeSelect")?.value || "custom_amounts";
        const budgetGroup = document.getElementById("scenarioTotalBudgetGroup");
        if (budgetGroup) {
            budgetGroup.style.display = mode === "custom_amounts" ? "none" : "block";
        }
        document.querySelectorAll(".scenario-leg-input").forEach((inp) => {
            if (mode === "equal_split") {
                inp.disabled = true;
                inp.placeholder = "Equal Split";
            } else if (mode === "percentage_weights") {
                inp.disabled = false;
                inp.placeholder = "Weight %";
            } else {
                inp.disabled = false;
                inp.placeholder = "Amount ₹";
            }
        });
    },

    addScenarioLegRow(symbol = "RELIANCE", val = 10000) {
        const container = document.getElementById("scenarioLegsContainer");
        if (!container) return;

        const mode = document.getElementById("scenarioModeSelect")?.value || "custom_amounts";
        const stocks = App.state.stocks || [];
        const optionsHtml = stocks
            .map(
                (s) =>
                    `<option value="${App.escapeHtml(s.symbol)}" ${
                        s.symbol === symbol ? "selected" : ""
                    }>${App.escapeHtml(s.symbol)} (${App.escapeHtml(s.sector)})</option>`
            )
            .join("");

        const row = document.createElement("div");
        row.className = "scenario-leg-row";
        row.innerHTML = `
            <select class="form-control scenario-leg-symbol">${optionsHtml}</select>
            <input
                type="number"
                class="form-control mono-num scenario-leg-input"
                value="${val}"
                min="1"
                step="any"
                ${mode === "equal_split" ? "disabled" : ""}
            />
            <button type="button" class="btn btn-outline-danger btn-xs" onclick="this.parentElement.remove()">✕</button>
        `;
        container.appendChild(row);
    },

    loadScenarioPreset(presetName) {
        const container = document.getElementById("scenarioLegsContainer");
        if (!container) return;
        container.innerHTML = "";

        const nameInput = document.getElementById("scenarioNameInput");
        const modeSelect = document.getElementById("scenarioModeSelect");
        const budgetInput = document.getElementById("scenarioTotalBudget");

        if (presetName === "ab_custom") {
            if (nameInput) nameInput.value = "Invest ₹10,000 in TCS vs ₹20,000 in HDFCBANK";
            if (modeSelect) modeSelect.value = "custom_amounts";
            this.onScenarioModeChange();
            this.addScenarioLegRow("TCS", 10000);
            this.addScenarioLegRow("HDFCBANK", 20000);
        } else if (presetName === "equal_basket") {
            if (nameInput) nameInput.value = "Equal ₹60,000 Investment Across 4 Sector Leaders";
            if (modeSelect) modeSelect.value = "equal_split";
            if (budgetInput) budgetInput.value = 60000;
            this.onScenarioModeChange();
            this.addScenarioLegRow("RELIANCE", 15000);
            this.addScenarioLegRow("TCS", 15000);
            this.addScenarioLegRow("ICICIBANK", 15000);
            this.addScenarioLegRow("SUNPHARMA", 15000);
        } else if (presetName === "pct_allocation") {
            if (nameInput) nameInput.value = "Custom Allocation (50% RELIANCE / 30% INFY / 20% ITC)";
            if (modeSelect) modeSelect.value = "percentage_weights";
            if (budgetInput) budgetInput.value = 50000;
            this.onScenarioModeChange();
            this.addScenarioLegRow("RELIANCE", 50);
            this.addScenarioLegRow("INFY", 30);
            this.addScenarioLegRow("ITC", 20);
        }

        this.runScenarioComparison();
    },

    async runScenarioComparison() {
        const name = document.getElementById("scenarioNameInput")?.value || "Hypothetical Scenario";
        const mode = document.getElementById("scenarioModeSelect")?.value || "custom_amounts";
        const horizon_days = Number(document.getElementById("scenarioHorizonSelect")?.value || 90);
        const total_investment = Number(document.getElementById("scenarioTotalBudget")?.value || 50000);
        const save = document.getElementById("scenarioSaveCheckbox")?.checked ?? false;

        const legRows = document.querySelectorAll("#scenarioLegsContainer .scenario-leg-row");
        const allocations = [];
        legRows.forEach((row) => {
            const sym = row.querySelector(".scenario-leg-symbol")?.value;
            const val = Number(row.querySelector(".scenario-leg-input")?.value || 0);
            if (sym) {
                if (mode === "percentage_weights") {
                    allocations.push({ symbol: sym, weight_pct: val });
                } else {
                    allocations.push({ symbol: sym, amount: val });
                }
            }
        });

        try {
            const res = await App.apiFetch("/api/scenarios/compare", {
                method: "POST",
                body: JSON.stringify({
                    portfolio_id: App.state.portfolioId,
                    name,
                    mode,
                    horizon_days,
                    total_investment,
                    allocations,
                    save,
                }),
            });
            this.renderScenarioResults(res);
        } catch (err) {
            App.showToast(err.message, "error");
        }
    },

    renderScenarioResults(res) {
        document.getElementById("scenResInitial").textContent = App.formatINR(res.initial_investment);
        document.getElementById("scenResFinal").textContent = App.formatINR(res.hypothetical_final_value);

        const pnlEl = document.getElementById("scenResPnl");
        if (pnlEl) {
            pnlEl.textContent = App.formatSignedINR(res.profit_loss);
            pnlEl.className = `mono-num ${res.profit_loss >= 0 ? "text-emerald" : "text-crimson"}`;
        }

        const retEl = document.getElementById("scenResReturn");
        if (retEl) {
            retEl.textContent = App.formatSignedPct(res.return_percentage);
            retEl.className = `mono-num ${res.return_percentage >= 0 ? "text-emerald" : "text-crimson"}`;
        }

        const riskSub = document.getElementById("scenarioOverallRiskText");
        if (riskSub) riskSub.textContent = res.risk_explanation;

        // Render Comparison Table
        const tbody = document.getElementById("scenarioResultsTableBody");
        if (tbody) {
            tbody.innerHTML = (res.allocations || [])
                .map((leg) => {
                    const isPos = leg.profit_loss >= 0;
                    const cls = isPos ? "text-emerald" : "text-crimson";
                    const badgeCls = isPos ? "badge-positive" : "badge-negative";
                    const r = leg.risk_metrics || {};
                    return `
                        <tr>
                            <td>
                                <strong>${App.escapeHtml(leg.symbol)}</strong>
                                <div class="kpi-meta">${App.escapeHtml(leg.sector)}</div>
                            </td>
                            <td class="text-right mono-num">${leg.weight_pct.toFixed(1)}%</td>
                            <td class="text-right mono-num">${App.formatINR(leg.initial_investment)}</td>
                            <td class="text-right mono-num"><strong>${App.formatINR(leg.hypothetical_final_value)}</strong></td>
                            <td class="text-right mono-num ${cls}">${App.formatSignedINR(leg.profit_loss)}</td>
                            <td class="text-right"><span class="badge ${badgeCls}">${App.formatSignedPct(leg.return_percentage)}</span></td>
                            <td class="text-right mono-num">${r.annualized_volatility_pct}%</td>
                            <td class="text-right mono-num text-crimson">${r.max_drawdown_pct}%</td>
                            <td><span class="badge badge-neutral">${App.escapeHtml(r.risk_level)}</span></td>
                        </tr>
                    `;
                })
                .join("");
        }

        // Render Risk Explanations
        const riskBox = document.getElementById("scenarioRiskExplanationsList");
        if (riskBox) {
            const items = (res.allocations || [])
                .map((l) => `<li><strong>${App.escapeHtml(l.symbol)}:</strong> ${App.escapeHtml(l.risk_explanation)}</li>`)
                .join("");
            riskBox.innerHTML = `
                <strong>Historical Risk &amp; Volatility Explanations:</strong>
                <ul style="padding-left:18px;margin-top:6px;">${items}</ul>
                <div class="kpi-meta mt-8"><em>${App.escapeHtml(res.disclaimer)}</em></div>
            `;
        }

        // Render Multi-Line Scenario Comparison Chart
        const canvas = document.getElementById("scenarioComparisonChart");
        if (!canvas) return;
        if (this.scenarioChart) this.scenarioChart.destroy();

        const palette = ["#1d4ed8", "#10b981", "#f59e0b", "#8b5cf6", "#ec4899", "#06b6d4"];
        const datasets = [
            {
                label: "Combined Scenario Value (₹)",
                data: res.timeline?.combined_values || [],
                borderColor: "#0f172a",
                borderWidth: 3,
                fill: false,
                tension: 0.22,
                pointRadius: 1.5,
            },
        ];

        (res.allocations || []).forEach((leg, i) => {
            datasets.push({
                label: `${leg.symbol} Leg (Init: ₹${leg.initial_investment.toLocaleString("en-IN")})`,
                data: leg.value_series || [],
                borderColor: palette[i % palette.length],
                borderWidth: 2,
                fill: false,
                tension: 0.22,
                pointRadius: 1,
            });
        });

        this.scenarioChart = new Chart(canvas, {
            type: "line",
            data: {
                labels: res.timeline?.dates || [],
                datasets,
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: { mode: "index", intersect: false },
                scales: {
                    y: {
                        ticks: {
                            callback: (v) => "₹" + Number(v).toLocaleString("en-IN"),
                        },
                    },
                },
            },
        });
    },
};
