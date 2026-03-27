# 🚀 Setup Guide: FastAPI + Streamlit Dashboard

This guide explains how to run the complete Dynamic Pricing system with automatic cron jobs and real-time monitoring.

## Architecture

```
📱 Streamlit Dashboard (Port 8501)
         ↓
    HTTP Requests
         ↓
⚡ FastAPI Server (Port 8000)
  ├─ Lifespan Event (APScheduler)
  ├─ Cron Job (Every 2 days)
  ├─ Pricing Endpoints
  └─ History/Stats
         ↓
💾 SQLite Database
         ↓
🤖 LangGraph Workflow
  ├─ Scraper Agent
  ├─ Pricing Agent
  └─ Auditor Agent
```

---

## Installation

### 1. Install Dependencies

```bash
cd /home/sanchit-kulkarni/TMLC/e-commerce-dynamic-pricing-calculator

# Create virtual environment (if not already done)
python3 -m venv venv
source venv/bin/activate

# Install all requirements
pip install -r requirements.txt

# Install Playwright browsers (for web scraping)
playwright install chromium
```

### 2. Set Environment Variables

Create a `.env` file:

```bash
cat > .env << EOF
GOOGLE_API_KEY=your-gemini-api-key-here
LOG_LEVEL=INFO
DATABASE_FILE=pricing_history.db
EOF
```

---

## Running the System

### Option A: Run Both API & Dashboard (Recommended)

Open **two terminals**:

**Terminal 1 - FastAPI Server:**
```bash
cd /home/sanchit-kulkarni/TMLC/e-commerce-dynamic-pricing-calculator
source venv/bin/activate
python main.py
```

This will output:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
✅ Scheduled cron job: Every 2 days
```

**Terminal 2 - Streamlit Dashboard:**
```bash
cd /home/sanchit-kulkarni/TMLC/e-commerce-dynamic-pricing-calculator
source venv/bin/activate
streamlit run streamlit_app.py
```

This will output:
```
You can now view your Streamlit app in your browser.
Local URL: http://localhost:8501
```

---

## API Endpoints

### Health Check
```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "healthy",
  "timestamp": "2024-03-27T10:30:00",
  "scheduler_running": true
}
```

### Trigger Pricing Calculation
```bash
curl -X POST http://localhost:8000/pricing/calculate \
  -H "Content-Type: application/json" \
  -d '{
    "product_id": 1,
    "product_name": "Premium Wireless Headphones",
    "cost_price": 5000.0,
    "competitor_urls": [
      "https://amazon.in/...",
      "https://flipkart.com/..."
    ]
  }'
```

### Get Latest Pricing for Product
```bash
curl http://localhost:8000/pricing/latest/1
```

### Get Pricing History
```bash
curl "http://localhost:8000/pricing/history?limit=50"
```

### Get Pricing Statistics
```bash
curl http://localhost:8000/pricing/stats
```

### Get Scheduler Status
```bash
curl http://localhost:8000/scheduler/status
```

### Manually Trigger Pricing Check
```bash
curl -X POST http://localhost:8000/scheduler/run-now
```

---

## Dashboard Features

### 📊 Overview Tab
- Total decisions made
- Approved/Escalated/Rejected counts
- Average risk score and confidence
- Decision distribution pie chart
- Risk score distribution histogram
- Data confidence distribution

### 📈 History Tab
- View all pricing decisions
- Filter by last N decisions
- Exportable table format

### ⚙️ Latest Decisions Tab
- Real-time view of recent decisions
- Risk indicators (🟢 low, 🟡 medium, 🔴 high)
- Status indicators (✅ Approved, ⚠️ Escalated, ❌ Failed)

### 🎛️ Controls Tab
- **Scheduler Status**: View next scheduled run
- **Manual Pricing Check**: Trigger immediate calculation
- **API Health**: Check API connectivity

---

## Cron Job Configuration

The system runs automatic pricing checks **every 2 days** via APScheduler.

To change the interval, edit `main.py`:

```python
scheduler.add_job(
    run_pricing_check,
    trigger="interval",
    days=2,  # ← Change this (1 for daily, 7 for weekly, etc.)
    id="pricing_check_job",
)
```

Or use cron syntax:

```python
scheduler.add_job(
    run_pricing_check,
    trigger="cron",
    hour=2,           # Run at 2 AM
    minute=0,
    day_of_week="0-4" # Monday-Friday
)
```

---

## Database

Pricing decisions are stored in **SQLite** (`pricing_history.db`).

### Schema

**pricing_decisions table:**
```
- id (PRIMARY KEY)
- product_id
- product_name
- cost_price
- suggested_price
- final_price
- status (APPROVED/ESCALATED/FAILED)
- auditor_decision (APPROVE/REJECT/ESCALATE)
- risk_score (0-1)
- price_confidence (0-1)
- created_at, updated_at
```

**competitor_prices table:**
```
- id (PRIMARY KEY)
- decision_id (FOREIGN KEY)
- competitor_price
- platform
- created_at
```

**audit_logs table:**
```
- id (PRIMARY KEY)
- decision_id (FOREIGN KEY)
- agent_phase
- message
- log_level
- created_at
```

---

## Logging

All events are logged to console with timestamps and severity levels.

Log output example:
```
2024-03-27 10:30:00,123 - graphs.nodes - INFO - 🔄 Starting SCRAPER NODE...
2024-03-27 10:30:15,456 - agents.scraper_agent - INFO - 
================================================================================
PHASE 1: SCRAPER AGENT
================================================================================
Product: Premium Wireless Headphones
URLs to scrape: 3
Prices collected: [5200.0, 5400.0, 5100.0]
...
```

---

## Advanced: Deploy with Gunicorn (Production)

For production, use Gunicorn instead of Uvicorn:

```bash
pip install gunicorn

# Run with 4 workers
gunicorn -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 main:app
```

---

## Troubleshooting

### Port 8000 Already in Use
```bash
lsof -i :8000
kill -9 <PID>
```

### Port 8501 Already in Use
```bash
lsof -i :8501
kill -9 <PID>
```

### Database Locked Error
```bash
# Remove old database and restart
rm pricing_history.db
python main.py
```

### Gemini API Errors
- Verify `GOOGLE_API_KEY` is set and valid
- Check API quotas in [Google Cloud Console](https://console.cloud.google.com)

### Playwright Install Issues
```bash
pip install --upgrade playwright
playwright install chromium
```

---

## Performance Tuning

1. **Scraper Concurrency**: Edit `scraper.py`
   ```python
   results = await asyncio.gather(*tasks, return_exceptions=True)  # All at once
   ```

2. **Pricing Check Frequency**: Edit `main.py` scheduler config

3. **Database Optimization**: Add indexes for frequent queries
   ```sql
   CREATE INDEX idx_product_id ON pricing_decisions(product_id);
   CREATE INDEX idx_created_at ON pricing_decisions(created_at DESC);
   ```

---

## Next Steps

1. ✅ Run FastAPI server with cron jobs
2. ✅ Open Streamlit dashboard for real-time monitoring
3. ✅ Configure monitored products in `main.py` (line ~100)
4. ✅ Set up Gemini API key for auditor agent
5. ⏭️ Add webhooks for Shopify/WooCommerce integration
6. ⏭️ Deploy to cloud (AWS ECS, GCP Cloud Run, etc.)

---

## Health Check Command

Monitor via simple bash loop:
```bash
watch -n 5 'curl -s http://localhost:8000/health | python -m json.tool'
```

---

Made with ❤️ for e-commerce pricing optimization
