/**
 * stocks.js - Stock Explorer, Live Search, Sector Filter, Market Simulation Step,
 * and Interactive Stock Details + 180-Day Historical Price Chart Modal.
 */

const StocksView = {
    detailChart: null,
    activeDetailSymbol: null,
    sectorsPopulated: false,

    async fetchAllStocksQuiet() {
        try {
            const data = await App.apiFetch("/api/stocks");
            App.state.stocks = data.stocks || [];
            App.renderMarketTicker(App.state.stocks);
            this.populateQuickTradeDropdown(App.state.stocks);
            this.populateSectorDropdown(data.sectors || []);
        } catch (err) {
            console.error("Failed to fetch stock master:", err);
        }
    },

    populateQuickTradeDropdown(stocks) {
        const select = document.getElementById("quickTradeSymbol");
        if (!select || !stocks.length) return;
        const prevVal = select.value;
        select.innerHTML = stocks
            .map(
                (s) =>
                    `<option value="${App.escapeHtml(s.symbol)}">${App.escapeHtml(s.symbol)} — ${App.formatINR(
                        s.current_price
                    )} (${App.formatSignedPct(s.percentage_change)})</option>`
            )
            .join("");
        if (prevVal && stocks.some((s) => s.symbol === prevVal)) {
            select.value = prevVal;
        }
    },

    populateSectorDropdown(sectors) {
        const select = document.getElementById("stockSectorFilter");
        if (!select || this.sectorsPopulated || !sectors.length) return;
        select.innerHTML =
            `<option value="ALL">All Market Sectors (${sectors.length})</option>` +
            sectors
                .map((sec) => `<option value="${App.escapeHtml(sec)}">${App.escapeHtml(sec)}</option>`)
                .join("");
        this.sectorsPopulated = true;
    },

    async loadStocks() {
        await this.applyFilters();
    },

    async applyFilters() {
        const search = document.getElementById("stockExplorerSearch")?.value || "";
        const sector = document.getElementById("stockSectorFilter")?.value || "ALL";
        const sortBy = document.getElementById("stockSortBy")?.value || "symbol";
        const sortDir = document.getElementById("stockSortDir")?.value || "asc";

        const params = new URLSearchParams({
            search,
            sector,
            sort_by: sortBy,
            sort_dir: sortDir,
        });

        try {
            const data = await App.apiFetch(`/api/stocks?${params.toString()}`);
            const srcLabel = document.getElementById("stocksDataSourceLabel");
            if (srcLabel && data.data_source) srcLabel.textContent = data.data_source;

            const cntBadge = document.getElementById("stocksResultCount");
            if (cntBadge) cntBadge.textContent = `${data.count} Stock(s)`;

            this.renderBreadthStrip(data.market_summary);
            this.renderStocksTable(data.stocks || []);
        } catch (err) {
            App.showToast(`Stock search error: ${err.message}`, "error");
        }
    },

    renderBreadthStrip(ms) {
        const strip = document.getElementById("marketBreadthStrip");
        if (!strip || !ms) return;

        const avgCls = ms.avg_change_pct >= 0 ? "text-emerald" : "text-crimson";
        strip.innerHTML = `
            <div class="breadth-item">
                <span class="kpi-label">ADVANCING STOCKS</span>
                <strong class="mono-num text-emerald">▲ ${ms.advancers}</strong>
            </div>
            <div class="breadth-item">
                <span class="kpi-label">DECLINING STOCKS</span>
                <strong class="mono-num text-crimson">▼ ${ms.decliners}</strong>
            </div>
            <div class="breadth-item">
                <span class="kpi-label">MARKET AVERAGE CHANGE</span>
                <strong class="mono-num ${avgCls}">${App.formatSignedPct(ms.avg_change_pct)}</strong>
            </div>
            <div class="breadth-item">
                <span class="kpi-label">TOP GAINER</span>
                <strong class="mono-num text-emerald">
                    ${ms.top_gainer ? `${App.escapeHtml(ms.top_gainer.symbol)} (${App.formatSignedPct(ms.top_gainer.percentage_change)})` : "N/A"}
                </strong>
            </div>
        `;
    },

    renderStocksTable(stocks) {
        const tbody = document.getElementById("stocksExplorerTableBody");
        if (!tbody) return;

        if (!stocks.length) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="10" class="text-muted" style="text-align:center; padding:28px;">
                        No stocks matched your search or sector filter.
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = stocks
            .map((s) => {
                const isPos = s.price_change >= 0;
                const changeCls = isPos ? "text-emerald" : "text-crimson";
                const badgeCls = isPos ? "badge-positive" : "badge-negative";
                return `
                    <tr>
                        <td>
                            <strong style="cursor:pointer;color:var(--accent-primary)" onclick="StocksView.openStockModal('${App.escapeHtml(s.symbol)}')">
                                ${App.escapeHtml(s.symbol)}
                            </strong>
                        </td>
                        <td style="cursor:pointer" onclick="StocksView.openStockModal('${App.escapeHtml(s.symbol)}')">
                            <strong>${App.escapeHtml(s.company_name)}</strong>
                        </td>
                        <td><span class="badge badge-neutral">${App.escapeHtml(s.sector)}</span></td>
                        <td class="text-right mono-num"><strong>${App.formatINR(s.current_price)}</strong></td>
                        <td class="text-right mono-num text-muted">${App.formatINR(s.previous_price)}</td>
                        <td class="text-right mono-num ${changeCls}">${App.formatSignedINR(s.price_change)}</td>
                        <td class="text-right"><span class="badge ${badgeCls}">${App.formatSignedPct(s.percentage_change)}</span></td>
                        <td class="text-right mono-num kpi-meta">
                            ${App.formatINR(s.week_52_low)} – ${App.formatINR(s.week_52_high)}
                        </td>
                        <td class="text-right mono-num">${s.pe_ratio.toFixed(1)}x</td>
                        <td class="text-right">
                            <button class="btn btn-secondary btn-xs" onclick="StocksView.openStockModal('${App.escapeHtml(s.symbol)}')">Chart &amp; Details</button>
                            <button class="btn btn-emerald btn-xs" onclick="PortfolioView.openOrderModal('BUY', '${App.escapeHtml(s.symbol)}')">Buy</button>
                            <button class="btn btn-crimson btn-xs" onclick="PortfolioView.openOrderModal('SELL', '${App.escapeHtml(s.symbol)}')">Sell</button>
                        </td>
                    </tr>
                `;
            })
            .join("");
    },

    async triggerMarketStep() {
        const btn = document.getElementById("btnSimulateTick");
        if (btn) btn.disabled = true;
        try {
            const res = await App.apiFetch("/api/stocks/simulate-tick", {
                method: "POST",
                body: JSON.stringify({ volatility: 1.0 }),
            });
            App.showToast(res.message, "info");
            await App.refreshAll();
        } catch (err) {
            App.showToast(`Market simulation failed: ${err.message}`, "error");
        } finally {
            if (btn) btn.disabled = false;
        }
    },

    async resetBenchmarkPrices() {
        try {
            const res = await App.apiFetch("/api/stocks/reset-prices", { method: "POST" });
            App.showToast(res.message, "success");
            await App.refreshAll();
        } catch (err) {
            App.showToast(err.message, "error");
        }
    },

    // ==================== STOCK DETAIL & INTERACTIVE PRICE CHART MODAL ====================
    async openStockModal(symbol, days = 90) {
        this.activeDetailSymbol = symbol;
        const modal = document.getElementById("stockDetailModal");
        if (modal) modal.style.display = "flex";
        await this.fetchAndRenderStockDetail(symbol, days);
    },

    closeStockModal() {
        const modal = document.getElementById("stockDetailModal");
        if (modal) modal.style.display = "none";
    },

    async loadStockChartRange(days, btnEl) {
        if (btnEl && btnEl.parentElement) {
            btnEl.parentElement.querySelectorAll(".seg-btn").forEach((b) => b.classList.remove("active"));
            btnEl.classList.add("active");
        }
        if (this.activeDetailSymbol) {
            await this.fetchAndRenderStockDetail(this.activeDetailSymbol, days);
        }
    },

    async fetchAndRenderStockDetail(symbol, days = 90) {
        try {
            const data = await App.apiFetch(
                `/api/stocks/${encodeURIComponent(symbol)}?days=${days}&portfolio_id=${App.state.portfolioId}`
            );
            const s = data.stock;
            const r = data.risk_metrics;
            const pos = data.user_position;

            document.getElementById("detailModalSymbol").textContent = s.symbol;
            document.getElementById("detailModalSector").textContent = s.sector;
            document.getElementById("detailModalCompany").textContent = `${s.company_name} • ${s.data_source}`;
            document.getElementById("detailModalPrice").textContent = App.formatINR(s.current_price);

            const chgBadge = document.getElementById("detailModalChangeBadge");
            if (chgBadge) {
                chgBadge.textContent = `${App.formatSignedINR(s.price_change)} (${App.formatSignedPct(
                    s.percentage_change
                )})`;
                chgBadge.className = `badge ${s.price_change >= 0 ? "badge-positive" : "badge-negative"}`;
            }

            const fundGrid = document.getElementById("detailFundamentalsGrid");
            if (fundGrid) {
                fundGrid.innerHTML = `
                    <div class="fund-box"><span>Previous Close</span><strong>${App.formatINR(s.previous_price)}</strong></div>
                    <div class="fund-box"><span>Day Range</span><strong>${App.formatINR(s.day_low)} – ${App.formatINR(s.day_high)}</strong></div>
                    <div class="fund-box"><span>52-Week Range</span><strong>${App.formatINR(s.week_52_low)} – ${App.formatINR(s.week_52_high)}</strong></div>
                    <div class="fund-box"><span>Volume</span><strong>${s.volume.toLocaleString("en-IN")}</strong></div>
                    <div class="fund-box"><span>Market Cap</span><strong>₹${s.market_cap_cr.toLocaleString("en-IN")} Cr</strong></div>
                    <div class="fund-box"><span>P/E Ratio &amp; Beta</span><strong>${s.pe_ratio.toFixed(1)}x | β ${s.beta.toFixed(2)}</strong></div>
                    <div class="fund-box"><span>Annualized Volatility</span><strong>${r.annualized_volatility_pct}% (${r.risk_level})</strong></div>
                    <div class="fund-box"><span>Max Drawdown (${days}D)</span><strong class="text-crimson">${r.max_drawdown_pct}%</strong></div>
                `;
            }

            const posBox = document.getElementById("detailUserPositionBox");
            if (posBox) {
                if (pos) {
                    const pCls = pos.profit_loss >= 0 ? "text-emerald" : "text-crimson";
                    posBox.innerHTML = `
                        <strong>Your Current Holding in ${App.escapeHtml(s.symbol)}:</strong>
                        <span class="mono-num">${pos.quantity} shares @ Avg ${App.formatINR(pos.average_price)}</span> •
                        Invested: <strong class="mono-num">${App.formatINR(pos.invested_value)}</strong> •
                        Current Value: <strong class="mono-num">${App.formatINR(pos.current_value)}</strong> •
                        P&amp;L: <strong class="mono-num ${pCls}">${App.formatSignedINR(pos.profit_loss)} (${App.formatSignedPct(pos.return_percentage)})</strong>
                    `;
                } else {
                    posBox.innerHTML = `You currently hold <strong>0 shares</strong> of ${App.escapeHtml(
                        s.symbol
                    )} in your portfolio. Click <strong>Buy Stock</strong> below to open a position.`;
                }
            }

            this.renderDetailChart(s.symbol, data.history || []);
        } catch (err) {
            App.showToast(err.message, "error");
        }
    },

    renderDetailChart(symbol, history) {
        const canvas = document.getElementById("stockDetailHistoryChart");
        if (!canvas) return;
        if (this.detailChart) {
            this.detailChart.destroy();
        }

        const labels = history.map((h) => h.date);
        const closes = history.map((h) => h.close);
        const isUp = closes.length > 1 ? closes[closes.length - 1] >= closes[0] : true;
        const color = isUp ? "#10b981" : "#ef4444";
        const bg = isUp ? "rgba(16, 185, 129, 0.14)" : "rgba(239, 68, 68, 0.14)";

        this.detailChart = new Chart(canvas, {
            type: "line",
            data: {
                labels,
                datasets: [
                    {
                        label: `${symbol} Simulated Closing Price (₹)`,
                        data: closes,
                        borderColor: color,
                        backgroundColor: bg,
                        borderWidth: 2.2,
                        fill: true,
                        tension: 0.22,
                        pointRadius: 1.5,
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

    tradeFromDetail(orderType) {
        const sym = this.activeDetailSymbol || "";
        this.closeStockModal();
        PortfolioView.openOrderModal(orderType, sym);
    },
};
