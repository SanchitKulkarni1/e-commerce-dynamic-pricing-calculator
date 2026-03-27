# ⚡ Quick Start: Run FastAPI + Streamlit

## 📌 Prerequisites
- Python 3.8+
- Virtual environment activated
- Dependencies installed: `pip install -r requirements.txt`

---

## 🚀 Step 1: Initialize Configuration

```bash
python config_manager.py
```

This creates `config.json` with default settings. Edit it to add your products:

```json
{
  "monitored_products": [
    {
      "product_id": 1,
      "product_name": "Your Product",
      "cost_price": 5000,
      "competitor_urls": [
        "https://amazon.in/...",
        "https://flipkart.com/..."
      ],
      "enabled": true
    }
  ]
}
```

---

## 🎯 Step 2: Start FastAPI Server

```bash
python main.py
```

**Expected Output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
2024-03-27 10:30:00,123 - main - INFO - 🚀 STARTING DYNAMIC PRICING API
✅ Scheduled cron job: Every 2 days
Next run: 2024-03-27 10:30:10
```

---

## 📊 Step 3: Start Streamlit Dashboard (New Terminal)

```bash
streamlit run streamlit_app.py
```

**Expected Output:**
```
You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://192.168.x.x:8501
```

---

## ✅ Step 4: Access the System

### FastAPI Endpoints:
- 🏥 Health: http://localhost:8000/health
- 📚 Docs: http://localhost:8000/docs
- 🔧 ReDoc: http://localhost:8000/redoc

### Streamlit Dashboard:
- 📊 Dashboard: http://localhost:8501

---

## 🎮 Quick Commands

### Trigger Manual Pricing Check (curl):
```bash
curl -X POST http://localhost:8000/pricing/calculate \
  -H "Content-Type: application/json" \
  -d '{
    "product_id": 1,
    "product_name": "Test Product",
    "cost_price": 5000,
    "competitor_urls": ["https://amazon.in/...", "https://flipkart.com/..."]
  }'
```

### View Pricing History:
```bash
curl http://localhost:8000/pricing/history?limit=10 | python -m json.tool
```

### Check Scheduler Status:
```bash
curl http://localhost:8000/scheduler/status
```

### Run Manual Check via API:
```bash
curl -X POST http://localhost:8000/scheduler/run-now
```

---

## 📂 File Structure

```
project/
├── main.py                    # FastAPI app with scheduler
├── config_manager.py          # Configuration management
├── database.py                # SQLite storage
├── streamlit_app.py           # Dashboard
├── config.json               # Monitored products (auto-created)
├── pricing_history.db        # Historical data (auto-created)
├── SETUP.md                  # Full documentation
└── agents/
    ├── scraper_agent.py      # Data collection
    ├── pricing_agent.py      # Pricing logic
    └── auditor_agent.py      # AI decisions
```

---

## 🔄 Automatic Cron Job

**Default**: Runs every 2 days

To change interval, edit `config.json`:

```json
{
  "scheduler": {
    "interval_days": 7,      // Change to 7 for weekly
    "run_on_startup": true,  // Run immediately on start
    "startup_delay_seconds": 10
  }
}
```

---

## 🛑 Stop the System

**Terminal 1 (API):** `Ctrl+C`
**Terminal 2 (Dashboard):** `Ctrl+C`

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| Port 8000 in use | `lsof -i :8000 && kill -9 <PID>` |
| Port 8501 in use | `lsof -i :8501 && kill -9 <PID>` |
| No monitored products | Edit `config.json` and add products |
| Gemini API errors | Set `GOOGLE_API_KEY` in `.env` |
| Database locked | `rm pricing_history.db && python main.py` |

---

## 📈 Next Steps

1. ✅ Verify API is running: http://localhost:8000/health
2. ✅ Open Streamlit dashboard: http://localhost:8501
3. ✅ Test manual pricing check via Controls tab
4. ✅ Wait 2 days for automatic cron job (or trigger manually)
5. ⏭️ View results in History tab
6. ⏭️ Deploy to production with Gunicorn

---

**💾 Data is automatically saved to `pricing_history.db`**
**📊 Full audit trails available in dashboard**
