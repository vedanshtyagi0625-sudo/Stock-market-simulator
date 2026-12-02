"""
AI Financial Learning Assistant Service.
Supports Google Gemini (GEMINI_API_KEY) and OpenAI (OPENAI_API_KEY) via environment variables,
with a context-aware Educational Financial Learning fallback when no external key is configured.
"""

import os
import requests
from typing import Any
from backend.services.portfolio_service import get_portfolio_data

EDUCATIONAL_DISCLAIMER = (
    "Educational Simulation Notice: This assistant explains financial mathematics, portfolio "
    "metrics, and diversification concepts for academic learning. It does not provide "
    "personalized investment advice or guarantee future market returns."
)


def get_ai_status() -> dict[str, Any]:
    """Check environment variables for Gemini or OpenAI API keys without exposing secrets."""
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

    if gemini_key and gemini_key not in ("your_gemini_api_key_here", ""):
        return {
            "configured": True,
            "provider": "Google Gemini API",
            "mode": "cloud_llm",
            "status_message": "Connected to Google Gemini API via server environment variable.",
            "disclaimer": EDUCATIONAL_DISCLAIMER,
        }
    if openai_key and openai_key not in ("your_openai_api_key_here", ""):
        return {
            "configured": True,
            "provider": "OpenAI API",
            "mode": "cloud_llm",
            "status_message": "Connected to OpenAI API via server environment variable.",
            "disclaimer": EDUCATIONAL_DISCLAIMER,
        }

    return {
        "configured": False,
        "provider": "Built-in Financial Learning Assistant (Local Mode)",
        "mode": "local_educational",
        "status_message": (
            "External AI API keys (GEMINI_API_KEY or OPENAI_API_KEY) are not configured in .env. "
            "Operating in Local Educational Mode with live SQLite portfolio analysis. "
            "To enable cloud LLM responses, add GEMINI_API_KEY or OPENAI_API_KEY to your .env file."
        ),
        "disclaimer": EDUCATIONAL_DISCLAIMER,
    }


def _build_portfolio_context_text(portfolio_data: dict[str, Any]) -> str:
    s = portfolio_data["summary"]
    d = portfolio_data["diversification"]
    holdings = portfolio_data["holdings"]

    lines = [
        f"Portfolio Name: {s['portfolio_name']}",
        f"Total Portfolio Value: ₹{s['total_portfolio_value']:,.2f}",
        f"Available Virtual Cash: ₹{s['available_cash']:,.2f} ({s['cash_allocation_pct']}%)",
        f"Total Invested Capital: ₹{s['total_invested']:,.2f}",
        f"Total Holding Value: ₹{s['total_holding_value']:,.2f} ({s['equity_allocation_pct']}%)",
        f"Unrealized Profit/Loss: ₹{s['total_profit_loss']:+,.2f} ({s['overall_return_pct']:+.2f}%)",
        f"Realized Profit/Loss: ₹{s['realized_pnl']:+,.2f}",
        f"Daily P&L Change: ₹{s['daily_pnl']:+,.2f} ({s['daily_return_pct']:+.2f}%)",
        f"Number of Stocks Held: {s['stocks_held_count']}",
        f"Diversification Score: {d['score']}/100 ({d['rating']}) - {d['explanation']}",
    ]
    if s["best_performing_stock"]:
        b = s["best_performing_stock"]
        lines.append(
            f"Best Performing Stock: {b['symbol']} (Return: {b['return_percentage']:+.2f}%, P&L: ₹{b['profit_loss']:+,.2f})"
        )
    if s["worst_performing_stock"]:
        w = s["worst_performing_stock"]
        lines.append(
            f"Worst Performing Stock: {w['symbol']} (Return: {w['return_percentage']:+.2f}%, P&L: ₹{w['profit_loss']:+,.2f})"
        )

    if holdings:
        lines.append("Active Holdings Breakdown:")
        for h in holdings:
            lines.append(
                f"  - {h['symbol']} ({h['sector']}): Qty={h['quantity']}, AvgBuy=₹{h['average_price']:,.2f}, "
                f"CurrPrice=₹{h['current_price']:,.2f}, Invested=₹{h['invested_value']:,.2f}, "
                f"CurrValue=₹{h['holding_value']:,.2f}, P&L=₹{h['profit_loss']:+,.2f} ({h['return_percentage']:+.2f}%)"
            )
    return "\n".join(lines)


def _generate_local_educational_response(
    question: str,
    portfolio_data: dict[str, Any] | None,
    authorized: bool,
) -> str:
    """
    Generate a detailed educational answer using actual SQLite portfolio numbers
    when authorized, covering calculations, P&L, performance summary, diversification, and concepts.
    """
    q = (question or "").strip().lower()
    s = portfolio_data["summary"] if (portfolio_data and authorized) else None
    d = portfolio_data["diversification"] if (portfolio_data and authorized) else None
    holdings = portfolio_data["holdings"] if (portfolio_data and authorized) else []

    # 1. Portfolio calculations & formulas
    if any(k in q for k in ["calculat", "formula", "math", "how is", "average price", "equation"]):
        resp = [
            "### Core Portfolio Valuation Formulas",
            "Every metric in this simulator is computed dynamically from SQLite using five foundational equations:",
            "1. **Holding Value** = `Quantity × Current Price`",
            "2. **Invested Value** = `Quantity × Average Purchase Price`",
            "3. **Profit / Loss (Unrealized)** = `Current Holding Value − Invested Value`",
            "4. **Return Percentage (%)** = `(Profit/Loss ÷ Invested Value) × 100`",
            "5. **Total Portfolio Value** = `Available Virtual Cash + Total Holding Value`",
            "",
            "When you buy additional shares of an existing holding, the **Weighted Average Purchase Price** is updated via:",
            "`New Avg Price = ((Old Qty × Old Avg Price) + (Buy Qty × Buy Price)) ÷ (Old Qty + Buy Qty)`",
        ]
        if s and holdings:
            top = holdings[0]
            resp.extend(
                [
                    "",
                    f"#### Live Example from Your Portfolio (`{top['symbol']}`):",
                    f"- **Quantity Held:** `{top['quantity']}` shares",
                    f"- **Invested Value:** `{top['quantity']} × ₹{top['average_price']:,.2f}` = **₹{top['invested_value']:,.2f}**",
                    f"- **Current Holding Value:** `{top['quantity']} × ₹{top['current_price']:,.2f}` = **₹{top['holding_value']:,.2f}**",
                    f"- **Profit / Loss:** `₹{top['holding_value']:,.2f} − ₹{top['invested_value']:,.2f}` = **₹{top['profit_loss']:+,.2f}** (**{top['return_percentage']:+.2f}%**)",
                ]
            )
        return "\n".join(resp)

    # 2. Diversification & sector risk
    if any(k in q for k in ["diversif", "sector", "concentration", "allocation", "risk"]):
        resp = [
            "### Portfolio Diversification & Sector Risk Analysis",
            "**Diversification** reduces unsystematic (company-specific or sector-specific) risk by spreading capital across uncorrelated industries.",
        ]
        if s and d:
            resp.extend(
                [
                    "",
                    f"- **Your Diversification Score:** **{d['score']} / 100** (*{d['rating']}*)",
                    f"- **Active Positions:** **{d['holding_count']}** stock(s) across **{d['sector_count']}** sector(s)",
                    f"- **Cash vs Equity Split:** **{s['cash_allocation_pct']}%** Virtual Cash | **{s['equity_allocation_pct']}%** Equities",
                    f"- **Assessment:** {d['explanation']}",
                ]
            )
            if d.get("sector_breakdown"):
                resp.append("\n#### Current Sector Weights:")
                for sec in d["sector_breakdown"]:
                    resp.append(
                        f"- **{sec['sector']}:** ₹{sec['value']:,.2f} (**{sec['weight_pct']}%** of equity)"
                    )
        else:
            resp.append(
                "\n*Enable 'Authorize Portfolio Data Context' to inspect your exact sector weights and concentration score.*"
            )
        return "\n".join(resp)

    # 3. Profit & Loss explanation
    if any(k in q for k in ["profit", "loss", "p&l", "pnl", "gain", "winner", "loser", "best", "worst"]):
        resp = [
            "### Profit & Loss (P&L) Breakdown",
            "- **Unrealized P&L** measures paper gains or losses on open positions (`Current Value − Invested Cost`). It fluctuates with market prices.",
            "- **Realized P&L** is locked in only when shares are sold (`(Sell Price − Average Purchase Price) × Sold Quantity`).",
        ]
        if s:
            resp.extend(
                [
                    "",
                    "#### Your Live Portfolio P&L:",
                    f"- **Total Invested Capital:** ₹{s['total_invested']:,.2f}",
                    f"- **Current Holding Value:** ₹{s['total_holding_value']:,.2f}",
                    f"- **Unrealized P&L:** **₹{s['total_profit_loss']:+,.2f}** (**{s['overall_return_pct']:+.2f}%**)",
                    f"- **Realized P&L (Closed Trades):** **₹{s['realized_pnl']:+,.2f}**",
                    f"- **Today's Intraday P&L Change:** **₹{s['daily_pnl']:+,.2f}** (**{s['daily_return_pct']:+.2f}%**)",
                ]
            )
            if s["best_performing_stock"] and s["worst_performing_stock"]:
                b = s["best_performing_stock"]
                w = s["worst_performing_stock"]
                resp.extend(
                    [
                        f"- **Best Performer:** `{b['symbol']}` at **{b['return_percentage']:+.2f}%** (₹{b['profit_loss']:+,.2f})",
                        f"- **Lagging Performer:** `{w['symbol']}` at **{w['return_percentage']:+.2f}%** (₹{w['profit_loss']:+,.2f})",
                    ]
                )
        return "\n".join(resp)

    # 4. Financial Concepts (PE ratio, beta, volatility, sharpe, drawdown)
    if any(k in q for k in ["p/e", "pe ratio", "beta", "volatility", "sharpe", "drawdown", "concept"]):
        return "\n".join(
            [
                "### Key Financial & Risk Concepts Explained",
                "- **P/E Ratio (Price-to-Earnings):** `Stock Price ÷ Earnings Per Share`. Indicates how much investors pay per ₹1 of corporate earnings.",
                "- **Beta (β):** Measures sensitivity to broader market movements. `β = 1.0` moves in line with the market; `β > 1.0` is more volatile; `β < 1.0` is defensive.",
                "- **Annualized Volatility (σ):** Standard deviation of daily returns multiplied by `√252` (trading days/year). Higher volatility implies wider price swings.",
                "- **Maximum Drawdown:** Largest peak-to-trough percentage decline over a historical period, measuring downside tail risk.",
                "- **Sharpe Ratio Proxy:** `(Annualized Return − Risk-Free Rate) ÷ Annualized Volatility`, measuring return earned per unit of risk.",
            ]
        )

    # Default: Comprehensive Portfolio Performance Summary
    if s:
        lines = [
            f"### Portfolio Performance Summary ({s['portfolio_name']})",
            f"- **Total Portfolio Value:** **₹{s['total_portfolio_value']:,.2f}** (Initial Capital: ₹{s['initial_cash']:,.2f})",
            f"- **Available Virtual Cash:** **₹{s['available_cash']:,.2f}** ({s['cash_allocation_pct']}% of portfolio)",
            f"- **Active Equity Invested:** **₹{s['total_invested']:,.2f}** across **{s['stocks_held_count']}** stock(s)",
            f"- **Current Equity Value:** **₹{s['total_holding_value']:,.2f}**",
            f"- **Unrealized Profit / Loss:** **₹{s['total_profit_loss']:+,.2f}** (**{s['overall_return_pct']:+.2f}%**)",
            f"- **Daily Performance:** **₹{s['daily_pnl']:+,.2f}** (**{s['daily_return_pct']:+.2f}%**)",
            f"- **Diversification Rating:** **{d['score']}/100 ({d['rating']})**",
        ]
        if holdings:
            lines.append("\n#### Position Summary:")
            for h in holdings[:6]:
                lines.append(
                    f"- **{h['symbol']}** ({h['quantity']} sh @ avg ₹{h['average_price']:,.2f}): "
                    f"Value **₹{h['holding_value']:,.2f}** | P&L **₹{h['profit_loss']:+,.2f}** (**{h['return_percentage']:+.2f}%**)"
                )
        lines.append(
            "\n*Tip: Ask me to 'Explain portfolio formulas', 'Analyze my profit and loss', 'Evaluate my diversification', or 'Explain Beta and P/E ratio'.*"
        )
        return "\n".join(lines)

    return (
        "### Financial Learning Assistant\n"
        "I can help explain:\n"
        "- **Portfolio Valuation & Average Cost Formulas**\n"
        "- **Unrealized vs. Realized Profit & Loss (P&L)**\n"
        "- **Sector Diversification & Concentration Risk**\n"
        "- **Financial Metrics (Beta, P/E Ratio, Volatility, Maximum Drawdown)**\n\n"
        "Check **'Authorize Portfolio Data Context'** if you want me to analyze your live SQLite portfolio figures."
    )


def ask_financial_assistant(
    question: str,
    portfolio_id: int = 1,
    include_portfolio_context: bool = True,
) -> dict[str, Any]:
    """
    Answer user financial learning questions using Gemini/OpenAI if configured,
    or the built-in deterministic Financial Learning Engine.
    """
    status = get_ai_status()
    portfolio_data = get_portfolio_data(portfolio_id) if include_portfolio_context else None
    context_text = (
        _build_portfolio_context_text(portfolio_data)
        if (portfolio_data and include_portfolio_context)
        else "User did not authorize live portfolio data sharing for this prompt."
    )

    system_instruction = (
        "You are an educational AI Financial Learning Assistant embedded inside a university "
        "Stock Market Portfolio Simulator. Explain portfolio calculations, profit/loss, "
        "performance metrics, diversification, and financial concepts clearly using INR (₹). "
        "Strictly adhere to safety guidelines: NEVER promise future returns or provide "
        "personalized real-money investment advice."
    )

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

    # Try Gemini if configured
    if gemini_key and gemini_key not in ("your_gemini_api_key_here", ""):
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
            prompt_body = (
                f"{system_instruction}\n\n"
                f"--- LIVE PORTFOLIO CONTEXT ---\n{context_text}\n\n"
                f"--- USER QUESTION ---\n{question}"
            )
            resp = requests.post(
                url,
                json={"contents": [{"parts": [{"text": prompt_body}]}]},
                timeout=12,
            )
            if resp.status_code == 200:
                data = resp.json()
                answer = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                )
                if answer:
                    return {
                        "answer": answer,
                        "provider": "Google Gemini API",
                        "configured": True,
                        "used_portfolio_context": include_portfolio_context,
                        "config_notice": status["status_message"],
                        "disclaimer": EDUCATIONAL_DISCLAIMER,
                    }
        except Exception:
            pass

    # Try OpenAI if configured
    if openai_key and openai_key not in ("your_openai_api_key_here", ""):
        try:
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {openai_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {
                            "role": "user",
                            "content": f"Portfolio Context:\n{context_text}\n\nQuestion: {question}",
                        },
                    ],
                    "temperature": 0.3,
                },
                timeout=12,
            )
            if resp.status_code == 200:
                data = resp.json()
                answer = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                if answer:
                    return {
                        "answer": answer,
                        "provider": "OpenAI API",
                        "configured": True,
                        "used_portfolio_context": include_portfolio_context,
                        "config_notice": status["status_message"],
                        "disclaimer": EDUCATIONAL_DISCLAIMER,
                    }
        except Exception:
            pass

    # Built-in Financial Learning Engine (works offline and without external API keys)
    fallback_answer = _generate_local_educational_response(
        question=question,
        portfolio_data=portfolio_data,
        authorized=include_portfolio_context,
    )
    return {
        "answer": fallback_answer,
        "provider": status["provider"],
        "configured": status["configured"],
        "used_portfolio_context": include_portfolio_context,
        "config_notice": status["status_message"],
        "disclaimer": EDUCATIONAL_DISCLAIMER,
    }
