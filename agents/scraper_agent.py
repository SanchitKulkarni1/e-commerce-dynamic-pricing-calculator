"""
Scraper Agent: Gathers data, validates it, assigns confidence score.
Detects anomalies like outliers or missing data.
Surfaces per-URL scraper errors for observability.
"""
import logging
from statistics import mean, stdev
from scraper import get_competitor_prices_async, get_scrape_errors
from graphs.state import PricingState

logger = logging.getLogger(__name__)


async def scraper_agent(state: PricingState):
    """
    Gathers data, validates it, assigns confidence score.
    Detects anomalies like outliers or missing data.
    Surfaces scraper errors in state for downstream visibility.
    """
    urls = state.get("competitor_urls", [])

    if not urls:
        state["competitor_prices"] = []
        state["price_confidence"] = 0.0
        state["anomalies_detected"] = ["No competitor URLs provided"]
        state["scraper_remarks"] = "CRITICAL: No data sources available"
        state["scraper_errors"] = ["No competitor URLs configured"]
        return state

    # Scrape prices (pass product name for Google search fallback)
    product_name = state.get("product_name", "")
    prices = await get_competitor_prices_async(urls, product_name)
    state["competitor_prices"] = prices

    # Collect scraper errors
    errors = get_scrape_errors()
    state["scraper_errors"] = errors

    # Calculate confidence and detect anomalies
    anomalies = []
    confidence = 1.0

    if not prices:
        anomalies.append("No prices scraped successfully")
        confidence = 0.0
    elif len(prices) < len(urls):
        failed = len(urls) - len(prices)
        anomalies.append(f"Only {len(prices)}/{len(urls)} URLs returned prices ({failed} failed)")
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
    if 0 < len(prices) < 2:
        anomalies.append("Insufficient pricing data (< 2 sources)")
        confidence *= 0.5

    # Surface scraper errors as anomalies
    if errors:
        anomalies.append(f"Scraper errors: {len(errors)}")
        # Don't double-penalize — confidence already penalized by missing prices

    state["price_confidence"] = max(0.0, confidence)
    state["anomalies_detected"] = anomalies
    state["scraper_remarks"] = f"Collected {len(prices)} prices with {confidence:.1%} confidence"

    # Logging
    logger.info("\n" + "=" * 80)
    logger.info("PHASE 1: SCRAPER AGENT")
    logger.info("=" * 80)
    logger.info(f"Product: {state.get('product_name', 'Unknown')}")
    logger.info(f"URLs to scrape: {len(urls)}")
    logger.info(f"Prices collected: {prices}")
    logger.info(f"Data confidence: {confidence:.1%}")
    if anomalies:
        logger.warning(f"Anomalies detected: {anomalies}")
    if errors:
        logger.warning(f"Scraper errors ({len(errors)}):")
        for err in errors:
            logger.warning(f"  ❌ {err}")
    logger.info(f"Status: {state['scraper_remarks']}")
    logger.info("=" * 80 + "\n")

    return state
