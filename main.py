"""
FastAPI application for Dynamic Pricing Calculator.
Includes:
- Lifespan event management
- APScheduler for cron jobs (every 2 days)
- Endpoints for pricing, history, and stats
- Background pricing checks
"""
import asyncio
import logging
import threading
from contextlib import asynccontextmanager
from typing import List, Dict, Any
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from apscheduler.schedulers.background import BackgroundScheduler

from graphs.graph import run_pricing_workflow_async
from database import PricingDatabase
from config_manager import PricingConfig

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Database & Config
db = PricingDatabase()
config = PricingConfig()

# Scheduler
scheduler = BackgroundScheduler()
scheduler.start()


# ============================================================================
# MODELS
# ============================================================================

class PricingRequest(BaseModel):
    """Request model for pricing calculation"""
    product_id: int
    product_name: str
    cost_price: float
    competitor_urls: List[str]


class PricingResponse(BaseModel):
    """Response model for pricing result"""
    product_id: int
    product_name: str
    cost_price: float
    suggested_price: float
    final_price: float
    status: str
    auditor_decision: str
    risk_score: float
    price_confidence: float


class PricingHistory(BaseModel):
    """Model for pricing history"""
    id: int
    product_id: int
    product_name: str
    cost_price: float
    suggested_price: float
    final_price: float
    status: str
    auditor_decision: str
    risk_score: float
    price_confidence: float
    created_at: str


# ============================================================================
# SCHEDULER TASKS
# ============================================================================

def run_async_in_new_loop(coro):
    """
    Safely run async code from a sync context by creating a new thread with its own event loop.
    This avoids "asyncio.run() cannot be called from a running event loop" errors.
    """
    result = []
    exception = []
    
    def thread_target():
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            res = loop.run_until_complete(coro)
            result.append(res)
        except Exception as e:
            exception.append(e)
        finally:
            loop.close()
    
    thread = threading.Thread(target=thread_target)
    thread.start()
    thread.join()
    
    if exception:
        raise exception[0]
    return result[0] if result else None


def run_pricing_check():
    """Background task: Run pricing check for monitored products"""
    logger.info("\n" + "#"*80)
    logger.info("# 📅 SCHEDULED PRICING CHECK INITIATED")
    logger.info(f"# Time: {datetime.now()}")
    logger.info("#"*80 + "\n")
    
    # Get monitored products from config
    monitored_products = config.get_monitored_products()
    
    if not monitored_products:
        logger.warning("⚠️ No monitored products enabled in config.json")
        return
    
    logger.info(f"📦 Processing {len(monitored_products)} products...\n")
    
    for product in monitored_products:
        try:
            state = {
                **product,
                "pricing_strategy": product.get("pricing_strategy", "competitive"),
                "competitor_prices": [],
                "price_confidence": 0.0,
                "anomalies_detected": [],
                "scraper_remarks": "",
                "scraper_errors": [],
                "suggested_price": 0.0,
                "pricing_rationale": "",
                "constraints_applied": [],
                "auditor_decision": "",
                "auditor_reasoning": "",
                "risk_score": 0.0,
                "risk_factors": [],
                "final_price": 0.0,
                "status": "",
            }
            
            # Run async workflow safely from sync context using a new thread
            result = run_async_in_new_loop(run_pricing_workflow_async(state))
            db.save_pricing_decision(result)
            
            logger.info(f"✅ Completed pricing check for {product['product_name']}")
        except Exception as e:
            logger.error(f"❌ Error during pricing check for {product['product_name']}: {e}")
    
    logger.info("\n" + "#"*80)
    logger.info("# ✅ SCHEDULED PRICING CHECK COMPLETED")
    logger.info("#"*80 + "\n")


# ============================================================================
# LIFESPAN
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan event manager.
    Starts scheduler on app startup, stops on shutdown.
    """
    logger.info("\n" + "="*80)
    logger.info("🚀 STARTING DYNAMIC PRICING API")
    logger.info("="*80 + "\n")
    
    # Get scheduler config
    scheduler_config = config.get_scheduler_config()
    
    if scheduler_config.get("enabled", True):
        interval_days = scheduler_config.get("interval_days", 2)
        startup_delay = scheduler_config.get("startup_delay_seconds", 10)
        
        # Schedule cron job
        next_run_time = datetime.now() + timedelta(seconds=startup_delay)
        scheduler.add_job(
            run_pricing_check,
            trigger="interval",
            days=interval_days,
            id="pricing_check_job",
            next_run_time=next_run_time
        )
        
        logger.info(f"✅ Scheduled cron job: Every {interval_days} day(s)")
        logger.info(f"   Next run: {scheduler.get_job('pricing_check_job').next_run_time}")
        
        # Run on startup if enabled
        if scheduler_config.get("run_on_startup", True):
            logger.info("🔄 Running initial pricing check on startup...")
            run_pricing_check()
    else:
        logger.warning("⚠️ Scheduler is disabled in config.json")
    
    yield
    
    # Shutdown
    logger.info("\n" + "="*80)
    logger.info("🛑 SHUTTING DOWN DYNAMIC PRICING API")
    logger.info("="*80 + "\n")
    scheduler.shutdown()


# ============================================================================
# FASTAPI APP
# ============================================================================

app = FastAPI(
    title="Dynamic Pricing Calculator",
    description="AI-powered pricing agent with autonomous decision making",
    version="1.0.0",
    lifespan=lifespan
)


# ============================================================================
# ENDPOINTS
# ============================================================================

@app.get("/health")
async def health_check() -> Dict[str, str]:
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "scheduler_running": "true" if scheduler.running else "false"
    }


@app.post("/pricing/calculate")
async def calculate_pricing(request: PricingRequest) -> PricingResponse:
    """
    Trigger immediate pricing calculation for a product.
    Returns: Final price and decision details.
    """
    logger.info(f"\n📊 MANUAL PRICING REQUEST: {request.product_name}")
    
    state = {
        "product_id": request.product_id,
        "product_name": request.product_name,
        "cost_price": request.cost_price,
        "competitor_urls": request.competitor_urls,
        "pricing_strategy": "competitive",
        "competitor_prices": [],
        "price_confidence": 0.0,
        "anomalies_detected": [],
        "scraper_remarks": "",
        "scraper_errors": [],
        "suggested_price": 0.0,
        "pricing_rationale": "",
        "constraints_applied": [],
        "auditor_decision": "",
        "auditor_reasoning": "",
        "risk_score": 0.0,
        "risk_factors": [],
        "final_price": 0.0,
        "status": "",
    }
    
    try:
        # Use async version directly in async endpoint
        result = await run_pricing_workflow_async(state)
        db.save_pricing_decision(result)
        
        return PricingResponse(
            product_id=result.get("product_id"),
            product_name=result.get("product_name"),
            cost_price=result.get("cost_price"),
            suggested_price=result.get("suggested_price"),
            final_price=result.get("final_price"),
            status=result.get("status"),
            auditor_decision=result.get("auditor_decision"),
            risk_score=result.get("risk_score"),
            price_confidence=result.get("price_confidence"),
        )
    except Exception as e:
        logger.error(f"Error in pricing calculation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/pricing/latest/{product_id}")
async def get_latest_pricing(product_id: int) -> Dict[str, Any]:
    """Get the latest pricing decision for a product"""
    decision = db.get_latest_decision(product_id)
    
    if not decision:
        raise HTTPException(
            status_code=404,
            detail=f"No pricing decision found for product {product_id}"
        )
    
    return decision


@app.get("/pricing/history")
async def get_pricing_history(limit: int = 50) -> Dict[str, Any]:
    """Get recent pricing decisions"""
    decisions = db.get_all_decisions(limit)
    
    return {
        "total": len(decisions),
        "decisions": decisions
    }


@app.get("/pricing/stats")
async def get_pricing_stats() -> Dict[str, Any]:
    """Get overall pricing statistics"""
    stats = db.get_stats()
    
    return {
        "timestamp": datetime.now().isoformat(),
        **stats
    }


@app.get("/scheduler/status")
async def get_scheduler_status() -> Dict[str, Any]:
    """Get background scheduler status"""
    job = scheduler.get_job("pricing_check_job")
    
    if not job:
        return {
            "status": "no_job",
            "message": "No pricing check job scheduled"
        }
    
    return {
        "status": "active" if job else "inactive",
        "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
        "trigger": str(job.trigger) if job else None
    }


@app.post("/scheduler/run-now")
async def trigger_pricing_check() -> Dict[str, str]:
    """Manually trigger pricing check"""
    logger.info("🔄 Manual trigger: Running pricing check now...")
    
    try:
        run_pricing_check()
        return {
            "status": "success",
            "message": "Pricing check completed successfully"
        }
    except Exception as e:
        logger.error(f"Error during manual pricing check: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# PRODUCT MANAGEMENT ENDPOINTS (DYNAMIC)
# ============================================================================

@app.get("/products/monitored")
async def get_monitored_products() -> Dict[str, Any]:
    """Get all monitored products"""
    products = config.get_monitored_products()
    return {
        "total": len(products),
        "products": products
    }


@app.get("/products/all")
async def get_all_products() -> Dict[str, Any]:
    """Get all products (including disabled)"""
    all_products = config.config.get("monitored_products", [])
    return {
        "total": len(all_products),
        "products": all_products
    }


@app.post("/products/add")
async def add_product(request: PricingRequest) -> Dict[str, Any]:
    """Add a new product to monitor"""
    new_product = {
        "product_id": request.product_id,
        "product_name": request.product_name,
        "cost_price": request.cost_price,
        "competitor_urls": request.competitor_urls,
        "enabled": True
    }
    
    if config.add_product(new_product):
        logger.info(f"✅ Added product: {request.product_name}")
        return {
            "status": "success",
            "message": f"Product '{request.product_name}' added successfully",
            "product": new_product
        }
    else:
        raise HTTPException(status_code=400, detail="Failed to add product")


@app.delete("/products/{product_id}")
async def remove_product(product_id: int) -> Dict[str, str]:
    """Remove a product from monitoring"""
    if config.remove_product(product_id):
        logger.info(f"✅ Removed product ID: {product_id}")
        return {
            "status": "success",
            "message": f"Product {product_id} removed successfully"
        }
    else:
        raise HTTPException(status_code=404, detail=f"Product {product_id} not found")


@app.put("/products/{product_id}")
async def update_product(product_id: int, request: PricingRequest) -> Dict[str, Any]:
    """Update product configuration"""
    updates = {
        "product_name": request.product_name,
        "cost_price": request.cost_price,
        "competitor_urls": request.competitor_urls,
    }
    
    if config.update_product(product_id, updates):
        logger.info(f"✅ Updated product ID: {product_id}")
        return {
            "status": "success",
            "message": f"Product {product_id} updated successfully",
            "updates": updates
        }
    else:
        raise HTTPException(status_code=404, detail=f"Product {product_id} not found")


@app.patch("/products/{product_id}/toggle")
async def toggle_product(product_id: int) -> Dict[str, Any]:
    """Enable/disable a product"""
    all_products = config.config.get("monitored_products", [])
    
    for product in all_products:
        if product.get("product_id") == product_id:
            product["enabled"] = not product.get("enabled", True)
            config.config["monitored_products"] = all_products
            config.save_config()
            
            status = "enabled" if product["enabled"] else "disabled"
            logger.info(f"✅ Product {product_id} {status}")
            
            return {
                "status": "success",
                "message": f"Product {product_id} {status}",
                "enabled": product["enabled"]
            }
    
    raise HTTPException(status_code=404, detail=f"Product {product_id} not found")


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
