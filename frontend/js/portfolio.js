/**
 * portfolio.js - Virtual Money Portfolio Manager, Order Execution Desk,
 * Holding CRUD (Add/Update/Remove), Transaction History, and Portfolio Reset.
 */

const PortfolioView = {
    allTransactions: [],

    async loadPortfolio() {
        try {
            const [portData, txData] = await Promise.all([
                App.apiFetch(`/api/portfolio?portfolio_id=${App.state.portfolioId}`),
                App.apiFetch(`/api/portfolio/transactions?portfolio_id=${App.state.portfolioId}&limit=300`),
            ]);

            const s = portData.summary;
            App.state.summary = s;
            App.state.holdings = portData.holdings || [];
            App.state.diversification = portData.diversification;
            this.allTransactions = txData.transactions || [];

            App.updateSidebarWallet(s);
            this.renderPortfolioToolbar(s);
            this.renderHoldingsTable(portData.holdings || []);
            this.renderTransactionsTable(this.allTransactions);
        } catch (err) {
            App.showToast(`Failed to load portfolio: ${err.message}`, "error");
        }
    },

    renderPortfolioToolbar(s) {
        const setEl = (id, text, cls = null) => {
            const el = document.getElementById(id);
            if (!el) return;
            el.textContent = text;
            if (cls !== null) el.className = cls;
        };

        setEl("portValStat", App.formatINR(s.total_portfolio_value));
        setEl("portInvStat", App.formatINR(s.total_invested));
        setEl("portCashStat", App.formatINR(s.available_cash));
        setEl(
            "portPnlStat",
            `${App.formatSignedINR(s.total_profit_loss)} (${App.formatSignedPct(s.overall_return_pct)})`,
            `mono-num ${s.total_profit_loss >= 0 ? "text-emerald" : "text-crimson"}`
        );
        setEl(
            "portRealizedStat",
            App.formatSignedINR(s.realized_pnl),
            `mono-num ${s.realized_pnl >= 0 ? "text-emerald" : "text-crimson"}`
        );
    },

    renderHoldingsTable(holdings) {
        const tbody = document.getElementById("portfolioHoldingsTableBody");
        if (!tbody) return;

        if (!holdings.length) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="11" class="text-muted" style="text-align:center; padding:28px;">
                        Your virtual portfolio currently holds 0 stocks and 100% cash. Click <strong>+ Buy Stock</strong> or <strong>Add / Edit Holding</strong> to start building positions.
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = holdings
            .map((h) => {
                const isPos = h.profit_loss >= 0;
                const pnlCls = isPos ? "text-emerald" : "text-crimson";
                const badgeCls = isPos ? "badge-positive" : "badge-negative";
                return `
                    <tr>
                        <td>
                            <strong style="cursor:pointer;color:var(--accent-primary)" onclick="StocksView.openStockModal('${App.escapeHtml(h.symbol)}')">
                                ${App.escapeHtml(h.symbol)}
                            </strong>
                            <div class="kpi-meta">${App.escapeHtml(h.company_name)}</div>
                        </td>
                        <td><span class="badge badge-neutral">${App.escapeHtml(h.sector)}</span></td>
                        <td class="text-right mono-num"><strong>${h.quantity}</strong></td>
                        <td class="text-right mono-num">${App.formatINR(h.average_price)}</td>
                        <td class="text-right mono-num">${App.formatINR(h.current_price)}</td>
                        <td class="text-right mono-num">${App.formatINR(h.invested_value)}</td>
                        <td class="text-right mono-num"><strong>${App.formatINR(h.holding_value)}</strong></td>
                        <td class="text-right mono-num ${pnlCls}">${App.formatSignedINR(h.profit_loss)}</td>
                        <td class="text-right"><span class="badge ${badgeCls}">${App.formatSignedPct(h.return_percentage)}</span></td>
                        <td class="text-right mono-num">${h.weight_in_portfolio_pct.toFixed(1)}%</td>
                        <td class="text-right">
                            <button class="btn btn-emerald btn-xs" onclick="PortfolioView.openOrderModal('BUY', '${App.escapeHtml(h.symbol)}')">Buy</button>
                            <button class="btn btn-crimson btn-xs" onclick="PortfolioView.openOrderModal('SELL', '${App.escapeHtml(h.symbol)}')">Sell</button>
                            <button class="btn btn-secondary btn-xs" onclick="PortfolioView.openManualHoldingModal('${App.escapeHtml(h.symbol)}', ${h.quantity}, ${h.average_price})">Edit</button>
                            <button class="btn btn-outline-danger btn-xs" onclick="PortfolioView.confirmRemoveHolding('${App.escapeHtml(h.symbol)}')">✕</button>
                        </td>
                    </tr>
                `;
            })
            .join("");
    },

    filterTransactions() {
        const symQuery = (document.getElementById("txFilterSymbol")?.value || "").trim().toUpperCase();
        const typeFilter = (document.getElementById("txFilterType")?.value || "ALL").toUpperCase();

        const filtered = this.allTransactions.filter((t) => {
            const matchSym =
                !symQuery ||
                t.symbol.toUpperCase().includes(symQuery) ||
                (t.company_name || "").toUpperCase().includes(symQuery);
            const matchType = typeFilter === "ALL" || t.transaction_type === typeFilter;
            return matchSym && matchType;
        });

        this.renderTransactionsTable(filtered);
    },

    renderTransactionsTable(transactions) {
        const tbody = document.getElementById("portfolioTransactionsTableBody");
        if (!tbody) return;

        if (!transactions.length) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="11" class="text-muted" style="text-align:center; padding:24px;">
                        No matching transactions found.
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = transactions
            .map((t) => {
                const isBuy = t.transaction_type === "BUY" || t.transaction_type === "ADD";
                const badgeCls = isBuy
                    ? "badge-positive"
                    : t.transaction_type === "SELL" || t.transaction_type === "REMOVE"
                    ? "badge-negative"
                    : "badge-neutral";
                const rpnl = Number(t.realized_pnl) || 0;
                const rpnlCls = rpnl > 0 ? "text-emerald" : rpnl < 0 ? "text-crimson" : "text-muted";
                return `
                    <tr>
                        <td class="mono-num text-muted">#${t.id}</td>
                        <td class="mono-num kpi-meta">${App.escapeHtml(t.timestamp)}</td>
                        <td><span class="badge ${badgeCls}">${App.escapeHtml(t.transaction_type)}</span></td>
                        <td><strong>${App.escapeHtml(t.symbol)}</strong></td>
                        <td>${App.escapeHtml(t.company_name)}</td>
                        <td class="text-right mono-num">${t.quantity}</td>
                        <td class="text-right mono-num">${App.formatINR(t.price)}</td>
                        <td class="text-right mono-num"><strong>${App.formatINR(t.total_amount)}</strong></td>
                        <td class="text-right mono-num ${rpnlCls}">${rpnl !== 0 ? App.formatSignedINR(rpnl) : "—"}</td>
                        <td class="text-right mono-num">${App.formatINR(t.cash_after)}</td>
                        <td class="kpi-meta">${App.escapeHtml(t.notes)}</td>
                    </tr>
                `;
            })
            .join("");
    },

    // ==================== BUY / SELL ORDER TICKET MODAL ====================
    openOrderModal(type = "BUY", preselectSymbol = "") {
        const modal = document.getElementById("orderModal");
        if (!modal) return;

        this.populateOrderStockDropdown(preselectSymbol);
        this.setOrderType(type);
        modal.style.display = "flex";
    },

    closeOrderModal() {
        const modal = document.getElementById("orderModal");
        if (modal) modal.style.display = "none";
    },

    populateOrderStockDropdown(preselectSymbol = "") {
        const select = document.getElementById("orderSymbolSelect");
        if (!select) return;

        const stocks = App.state.stocks || [];
        select.innerHTML = stocks
            .map(
                (s) =>
                    `<option value="${App.escapeHtml(s.symbol)}">${App.escapeHtml(s.symbol)} — ${App.escapeHtml(
                        s.company_name
                    )} (${App.formatINR(s.current_price)})</option>`
            )
            .join("");

        if (preselectSymbol) {
            select.value = preselectSymbol.toUpperCase();
        }
    },

    setOrderType(type) {
        const cleanType = type === "SELL" ? "SELL" : "BUY";
        const typeInput = document.getElementById("orderModalType");
        const tabBuy = document.getElementById("tabOrderBuy");
        const tabSell = document.getElementById("tabOrderSell");
        const submitBtn = document.getElementById("orderSubmitBtn");

        if (typeInput) typeInput.value = cleanType;
        if (tabBuy) tabBuy.className = `order-tab ${cleanType === "BUY" ? "active-buy" : ""}`;
        if (tabSell) tabSell.className = `order-tab ${cleanType === "SELL" ? "active-sell" : ""}`;

        if (submitBtn) {
            submitBtn.textContent = cleanType === "BUY" ? "Confirm BUY Order" : "Confirm SELL Order";
            submitBtn.className = `btn ${cleanType === "BUY" ? "btn-emerald" : "btn-crimson"}`;
        }

        this.updateOrderPreview();
    },

    adjustOrderQty(val) {
        const qtyInput = document.getElementById("orderQuantityInput");
        if (qtyInput) {
            qtyInput.value = val;
            this.updateOrderPreview();
        }
    },

    setMaxOrderQty() {
        const type = document.getElementById("orderModalType")?.value || "BUY";
        const sym = document.getElementById("orderSymbolSelect")?.value || "";
        const stock = (App.state.stocks || []).find((s) => s.symbol === sym);
        const holding = (App.state.holdings || []).find((h) => h.symbol === sym);
        const cash = App.state.summary?.available_cash || 0;
        const qtyInput = document.getElementById("orderQuantityInput");
        if (!qtyInput) return;

        if (type === "BUY" && stock && stock.current_price > 0) {
            const maxBuy = Math.max(1, Math.floor(cash / stock.current_price));
            qtyInput.value = maxBuy;
        } else if (type === "SELL") {
            qtyInput.value = holding ? holding.quantity : 1;
        }
        this.updateOrderPreview();
    },

    updateOrderPreview() {
        const type = document.getElementById("orderModalType")?.value || "BUY";
        const sym = document.getElementById("orderSymbolSelect")?.value || "";
        const qtyRaw = document.getElementById("orderQuantityInput")?.value;
        const qty = Number(qtyRaw) || 0;

        const stock = (App.state.stocks || []).find((s) => s.symbol === sym);
        const holding = (App.state.holdings || []).find((h) => h.symbol === sym);
        const availCash = Number(App.state.summary?.available_cash) || 0;

        const price = stock ? Number(stock.current_price) : 0;
        const ownedQty = holding ? Number(holding.quantity) : 0;
        const totalAmt = qty > 0 ? qty * price : 0;

        const quoteEl = document.getElementById("orderQuotePrice");
        const ownedEl = document.getElementById("orderOwnedShares");
        const cashEl = document.getElementById("orderAvailableCash");
        const estEl = document.getElementById("orderEstimatedTotal");
        const projEl = document.getElementById("orderProjectedCash");
        const warnEl = document.getElementById("orderValidationWarning");
        const submitBtn = document.getElementById("orderSubmitBtn");

        if (quoteEl) quoteEl.textContent = App.formatINR(price);
        if (ownedEl) ownedEl.textContent = `${ownedQty} share(s)`;
        if (cashEl) cashEl.textContent = App.formatINR(availCash);
        if (estEl) estEl.textContent = App.formatINR(totalAmt);

        const projectedCash = type === "BUY" ? availCash - totalAmt : availCash + totalAmt;
        if (projEl) {
            projEl.textContent = App.formatINR(projectedCash);
            projEl.className = `mono-num ${projectedCash < 0 ? "text-crimson" : "text-emerald"}`;
        }

        let warningMsg = "";
        if (!Number.isInteger(qty) || qty <= 0) {
            warningMsg = "Quantity must be a positive whole number of shares.";
        } else if (type === "BUY" && totalAmt > availCash) {
            warningMsg = `Insufficient virtual cash! Order requires ${App.formatINR(
                totalAmt
            )}, but available cash is ${App.formatINR(availCash)}.`;
        } else if (type === "SELL" && qty > ownedQty) {
            warningMsg = `Insufficient holdings! Cannot sell ${qty} shares of ${sym} (You own ${ownedQty} shares).`;
        }

        if (warnEl) {
            if (warningMsg) {
                warnEl.style.display = "block";
                warnEl.textContent = warningMsg;
            } else {
                warnEl.style.display = "none";
                warnEl.textContent = "";
            }
        }
        if (submitBtn) {
            submitBtn.disabled = Boolean(warningMsg);
        }
    },

    async submitOrderModal() {
        const type = document.getElementById("orderModalType")?.value || "BUY";
        const symbol = document.getElementById("orderSymbolSelect")?.value || "";
        const quantity = Number(document.getElementById("orderQuantityInput")?.value);
        const notes = document.getElementById("orderNotesInput")?.value || "";

        const endpoint = type === "SELL" ? "/api/portfolio/sell" : "/api/portfolio/buy";

        try {
            const res = await App.apiFetch(endpoint, {
                method: "POST",
                body: JSON.stringify({
                    portfolio_id: App.state.portfolioId,
                    symbol,
                    quantity,
                    notes,
                }),
            });
            App.showToast(res.message, "success");
            this.closeOrderModal();
            await App.refreshAll();
        } catch (err) {
            App.showToast(err.message, "error");
        }
    },

    // ==================== ADD / UPDATE / REMOVE HOLDINGS ====================
    openManualHoldingModal(symbol = "", qty = 10, avgPrice = 1500) {
        const modal = document.getElementById("manualHoldingModal");
        const symSelect = document.getElementById("manualHoldingSymbol");
        const qtyInput = document.getElementById("manualHoldingQty");
        const avgInput = document.getElementById("manualHoldingAvgPrice");
        if (!modal || !symSelect) return;

        const stocks = App.state.stocks || [];
        symSelect.innerHTML = stocks
            .map(
                (s) =>
                    `<option value="${App.escapeHtml(s.symbol)}">${App.escapeHtml(s.symbol)} — ${App.escapeHtml(
                        s.company_name
                    )} (Curr: ${App.formatINR(s.current_price)})</option>`
            )
            .join("");

        if (symbol) {
            symSelect.value = symbol;
            if (qtyInput) qtyInput.value = qty;
            if (avgInput) avgInput.value = avgPrice;
        } else if (stocks.length) {
            symSelect.value = stocks[0].symbol;
            if (avgInput) avgInput.value = stocks[0].current_price;
        }

        modal.style.display = "flex";
    },

    closeManualHoldingModal() {
        const modal = document.getElementById("manualHoldingModal");
        if (modal) modal.style.display = "none";
    },

    async submitManualHolding() {
        const symbol = document.getElementById("manualHoldingSymbol")?.value || "";
        const quantity = Number(document.getElementById("manualHoldingQty")?.value);
        const average_price = Number(document.getElementById("manualHoldingAvgPrice")?.value);
        const reconcile_cash = document.getElementById("manualHoldingReconcile")?.checked ?? true;

        try {
            const res = await App.apiFetch("/api/portfolio/holdings", {
                method: "POST",
                body: JSON.stringify({
                    portfolio_id: App.state.portfolioId,
                    symbol,
                    quantity,
                    average_price,
                    reconcile_cash,
                }),
            });
            App.showToast(res.message, "success");
            this.closeManualHoldingModal();
            await App.refreshAll();
        } catch (err) {
            App.showToast(err.message, "error");
        }
    },

    async confirmRemoveHolding(symbol) {
        try {
            const res = await App.apiFetch(
                `/api/portfolio/holdings/${encodeURIComponent(symbol)}?portfolio_id=${App.state.portfolioId}`,
                { method: "DELETE" }
            );
            App.showToast(res.message, "success");
            await App.refreshAll();
        } catch (err) {
            App.showToast(err.message, "error");
        }
    },

    // ==================== PORTFOLIO RESET MODAL ====================
    openResetModal() {
        const modal = document.getElementById("resetPortfolioModal");
        if (modal) modal.style.display = "flex";
    },

    closeResetModal() {
        const modal = document.getElementById("resetPortfolioModal");
        if (modal) modal.style.display = "none";
    },

    async confirmResetPortfolio() {
        const initial_cash = Number(document.getElementById("resetInitialCashInput")?.value || 100000);
        const mode = document.getElementById("resetModeSelect")?.value || "empty";

        try {
            const res = await App.apiFetch("/api/portfolio/reset", {
                method: "POST",
                body: JSON.stringify({
                    portfolio_id: App.state.portfolioId,
                    initial_cash,
                    mode,
                }),
            });
            App.showToast(res.message, "success");
            this.closeResetModal();
            await App.refreshAll();
        } catch (err) {
            App.showToast(err.message, "error");
        }
    },
};
