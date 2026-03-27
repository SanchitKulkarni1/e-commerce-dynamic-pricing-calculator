"""
Scraper Agent: Gathers data, validates it, assigns confidence score.
Detects anomalies like outliers or missing data.
"""
import logging
from statistics import mean, stdev
from scraper import get_competitor_prices_async
from graphs.state import PricingState

logger = logging.getLogger(__name__)


async def scraper_agent(state: PricingState):
    """
    Gathers data, validates it, assigns confidence score.
    Detects anomalies like outliers or missing data.
    """
    urls = state.get("competitor_urls", [])
    
    if not urls:
        state["competitor_prices"] = []
        state["price_confidence"] = 0.0
        state["anomalies_detected"] = ["No competitor URLs provided"]
        state["scraper_remarks"] = "CRITICAL: No data sources available"
        return state
    
    # Scrape prices
    prices = await get_competitor_prices_async(urls)
    state["competitor_prices"] = prices
    
    # Calculate confidence and detect anomalies
    anomalies = []
    confidence = 1.0
    
    if not prices:
        anomalies.append("No prices scraped successfully")
        confidence = 0.0
    elif len(prices) < len(urls):
        anomalies.append(f"Only {len(prices)}/{len(urls)} URLs scraped successfully")
        confidence *= 0.7
    
    # Detect outliers using standard deviation
    if len(prices) >= 3:
        avg = mean(prices)
        std = stdev(prices)
        outliers = [p for p in prices if abs(p - avg) > 2 * std]
        if outliers:
            anomalies.append(f"Outliers detected: {outliers}")
            confidence *= 0.85
    
    # Penalize if too few data points
    if len(prices) < 2:
        anomalies.append("Insufficient pricing data (< 2 sources)")
        confidence *= 0.5
    
    state["price_confidence"] = max(0.0, confidence)
    state["anomalies_detected"] = anomalies
    state["scraper_remarks"] = f"Collected {len(prices)} prices with {confidence:.1%} confidence"
    
    # Logging
    logger.info("\n" + "="*80)
    logger.info("PHASE 1: SCRAPER AGENT")
    logger.info("="*80)
    logger.info(f"Product: {state.get('product_name', 'Unknown')}")
    logger.info(f"URLs to scrape: {len(urls)}")
    logger.info(f"Prices collected: {prices}")
    logger.info(f"Data confidence: {confidence:.1%}")
    if anomalies:
        logger.warning(f"Anomalies detected: {anomalies}")
    logger.info(f"Status: {state['scraper_remarks']}")
    logger.info("="*80 + "\n")
    
    return state
