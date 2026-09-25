# 💸 Dynamic Pricing Agent for E-Commerce

An autonomous multi-agent system that **monitors competitor prices, recommends a selling price, and audits every decision** before applying it. It runs on a schedule and comes with a live observability dashboard.

## How it works

A LangGraph workflow runs for each monitored product:

```
scraper ──▶ pricing ──▶ auditor ──▶ apply
```

| Agent | Responsibility |
|---|---|
| **Scraper** | Headless-browser scraping of competitor listings (Amazon, Flipkart, …) with Playwright + BeautifulSoup. Validates the data, flags outliers and assigns a confidence score. Per-URL errors are surfaced for observability. |
| **Pricing** | Applies one of five strategies (`competitive`, `cost_plus`, `penetration`, `premium`, `time_decay`) within margin guard-rails (min / max margin, undercut %). |
| **Auditor** | An LLM (Gemini) reviews data confidence, sample size, margin health and anomalies, then returns **APPROVE / REJECT / ESCALATE**, using configurable risk thresholds. |
| **Apply** | Persists the decision and full audit trail to the pricing history DB. |

A FastAPI service runs the workflow on a cron schedule with APScheduler (every 2 days by default, plus once on startup). You can also trigger it on demand.

## Features

- 🛰️ Scheduled and on-demand competitor price checks
- 🧮 Five pricing strategies with hard floor / ceiling rules
- 🛡️ LLM auditor with human escalation for risky changes
- 📊 Streamlit dashboard with tabs for Overview, History, Decisions, Controls and Products
- 🧾 Full decision history and stats for every product

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Service health |
| `POST` | `/pricing/calculate` | Run the pricing workflow for a product |
| `GET` | `/pricing/latest/{product_id}` | Latest decision for a product |
| `GET` | `/pricing/history` · `/pricing/stats` | Decision history and aggregates |
| `GET` / `POST` | `/scheduler/status` · `/scheduler/run-now` | Inspect or trigger the scheduler |
| `GET` / `POST` / `PUT` / `DELETE` | `/products/...` | Manage monitored products |

## Tech stack

Python · FastAPI · LangGraph · Google Gemini · Playwright · BeautifulSoup · APScheduler · SQLite · Streamlit · Plotly

## Run locally

```bash
pip install -r requirements.txt
playwright install chromium
echo "GOOGLE_API_KEY=your_key" > .env

python main.py            # API on http://localhost:8000
streamlit run app.py      # dashboard (talks to the API)
```

Edit `config.json` to set the monitored products, competitor URLs, pricing rules and schedule. See [`project.md`](project.md) for the full design notes.
