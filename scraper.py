"""
Web scraper for collecting product data from e-commerce platforms.
Uses httpx with robust anti-bot evasion (realistic headers, cookies, retries).
Dropped Playwright to avoid asyncio event loop conflicts with APScheduler.
"""
import asyncio
import os
import re
import logging
import random
import time
from typing import Dict, List, Optional
from urllib.parse import urlencode

import httpx
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Track per-URL errors for observability
_scrape_errors: List[str] = []


def get_scrape_errors() -> List[str]:
    """Return and clear accumulated scrape errors."""
    global _scrape_errors
    errors = list(_scrape_errors)
    _scrape_errors = []
    return errors


def _record_error(url: str, msg: str):
    global _scrape_errors
    platform = _platform_from_url(url)
    entry = f"[{platform}] {msg}"
    _scrape_errors.append(entry)
    logger.warning(f"🔴 SCRAPER: {entry}")


def _platform_from_url(url: str) -> str:
    if "amazon" in url:
        return "Amazon"
    elif "flipkart" in url:
        return "Flipkart"
    elif "myntra" in url:
        return "Myntra"
    return "Unknown"


# ============================================================================
# REALISTIC BROWSER HEADERS (rotated per request)
# ============================================================================

def _get_amazon_headers() -> dict:
    """Headers that mimic a real Chrome browser visiting Amazon India."""
    return {
        "User-Agent": random.choice([
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        ]),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Cache-Control": "max-age=0",
        "Sec-Ch-Ua": '"Chromium";v="131", "Not_A Brand";v="24"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Linux"',
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
        "Referer": "https://www.google.com/",
    }


def _get_flipkart_headers() -> dict:
    """Headers for Flipkart."""
    return {
        "User-Agent": random.choice([
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        ]),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-IN,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Cache-Control": "no-cache",
        "Sec-Ch-Ua": '"Chromium";v="131", "Not_A Brand";v="24"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Linux"',
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Upgrade-Insecure-Requests": "1",
    }


# ============================================================================
# PRICE EXTRACTION HELPERS
# ============================================================================

def _extract_price_from_text(text: str) -> Optional[float]:
    """Extract numeric price from text like '₹1,19,900' or '119900'."""
    if not text:
        return None
    # Remove currency symbols, commas, spaces, non-breaking spaces
    cleaned = re.sub(r'[₹$,\s\u00a0\xa0]', '', text.strip())
    match = re.search(r'(\d+\.?\d*)', cleaned)
    if match:
        try:
            val = float(match.group(1))
            return val
        except ValueError:
            pass
    return None


def _find_prices_regex(page_text: str, min_price: float = 100, max_price: float = 500000) -> List[float]:
    """Regex scan for ₹-prefixed prices in page text."""
    patterns = re.findall(r'₹\s*([\d,]+(?:\.\d{1,2})?)', page_text)
    prices = []
    for p in patterns:
        val = _extract_price_from_text(p)
        if val and min_price < val < max_price:
            prices.append(val)
    return prices


# ============================================================================
# AMAZON PRICE EXTRACTION (multiple strategies)
# ============================================================================

def extract_amazon_price(soup: BeautifulSoup) -> Optional[float]:
    """Extract price from Amazon page."""
    selectors = [
        "span.a-price span.a-offscreen",
        "span.a-price-whole",
        "#priceblock_dealprice",
        "#priceblock_ourprice",
        "#corePrice_feature_div span.a-offscreen",
        "span.a-color-price",
        "span[data-a-color='price'] span.a-offscreen",
        "div.s-result-item span.a-price span.a-offscreen",
        "div.a-section span.a-price span.a-offscreen",
        ".priceToPay span.a-offscreen",
    ]

    for css in selectors:
        try:
            elems = soup.select(css)
            for elem in elems:
                price = _extract_price_from_text(elem.get_text())
                if price and 100 < price < 500000:
                    return price
        except Exception:
            continue

    # Regex fallback on page text
    prices = _find_prices_regex(soup.get_text())
    if prices:
        # Return the most common price (likely the product price)
        from collections import Counter
        counter = Counter(prices)
        return counter.most_common(1)[0][0]

    return None


# ============================================================================
# FLIPKART PRICE EXTRACTION (multiple strategies)
# ============================================================================

def extract_flipkart_price(soup: BeautifulSoup) -> Optional[float]:
    """Extract price from Flipkart page."""
    selectors = [
        "div.Nx9bqj",
        "div._30jeq3",
        "div.Nx9bqj.CxhGGd",
        "div._25b18c div._30jeq3",
        "div._16Jk6d",
        "span._2_R_DZ",
        "div.hl05eU div.Nx9bqj",
    ]

    for css in selectors:
        try:
            elems = soup.select(css)
            for elem in elems:
                price = _extract_price_from_text(elem.get_text())
                if price and 100 < price < 500000:
                    return price
        except Exception:
            continue

    # Regex fallback
    prices = _find_prices_regex(soup.get_text())
    if prices:
        from collections import Counter
        counter = Counter(prices)
        return counter.most_common(1)[0][0]

    return None


# ============================================================================
# HTTP SCRAPER with anti-bot evasion
# ============================================================================

async def _http_fetch(url: str, headers: dict, retries: int = 3) -> Optional[str]:
    """Fetch a URL with retries, delays, and cookie jar for session persistence."""
    jar = httpx.Cookies()

    for attempt in range(retries):
        try:
            # Random delay between attempts (longer on retries)
            delay = random.uniform(1.5, 3.0) + (attempt * 2)
            await asyncio.sleep(delay)

            async with httpx.AsyncClient(
                follow_redirects=True,
                timeout=25.0,
                cookies=jar,
            ) as client:
                response = await client.get(url, headers=headers)

                # Save cookies for session realism
                jar.update(response.cookies)

                if response.status_code == 200:
                    html = response.text

                    # Check if we got a CAPTCHA or bot detection page
                    if "captcha" in html.lower() or "robot" in html.lower()[:500]:
                        logger.warning(f"  ⚠️ CAPTCHA/bot detection on attempt {attempt + 1}")
                        if attempt < retries - 1:
                            continue
                        _record_error(url, "Got CAPTCHA/bot detection page")
                        return None

                    return html

                elif response.status_code == 503:
                    logger.warning(f"  ⚠️ HTTP 503 on attempt {attempt + 1} — anti-bot")
                    if attempt < retries - 1:
                        continue
                    _record_error(url, f"HTTP 503 — blocked by anti-bot after {retries} attempts")
                    return None

                elif response.status_code == 403:
                    _record_error(url, "HTTP 403 — access forbidden")
                    return None

                elif response.status_code == 404:
                    _record_error(url, "HTTP 404 — product page not found")
                    return None

                else:
                    logger.warning(f"  ⚠️ HTTP {response.status_code} on attempt {attempt + 1}")
                    if attempt < retries - 1:
                        continue
                    _record_error(url, f"HTTP {response.status_code} after {retries} attempts")
                    return None

        except httpx.TimeoutException:
            logger.warning(f"  ⚠️ Timeout on attempt {attempt + 1}")
            if attempt < retries - 1:
                continue
            _record_error(url, f"Request timed out after {retries} attempts")
            return None

        except Exception as e:
            logger.warning(f"  ⚠️ Error on attempt {attempt + 1}: {e}")
            if attempt < retries - 1:
                continue
            _record_error(url, f"Error: {str(e)[:80]}")
            return None

    return None


# ============================================================================
# GOOGLE SHOPPING FALLBACK
# Uses SerpApi to reliably extract prices from Google Shopping results
# ============================================================================

async def _google_price_search(product_name: str, platform: str = "") -> Optional[float]:
    """
    Search Google for product price using SerpApi.
    Extracts prices cleanly from shopping or organic results JSON.
    """
    api_key = os.getenv("SERPAPI_KEY") or os.getenv("SERP_API_KEY")
    if not api_key:
        logger.warning("  ⚠️ SerpApi key not found in environment, skipping Google fallback")
        return None

    query = f"{product_name} price india {platform}".strip()
    
    # Try Google Shopping tab first
    params = {
        "engine": "google",
        "q": query,
        "gl": "in",
        "hl": "en",
        "tbm": "shop",
        "api_key": api_key,
    }
    
    search_url = f"https://serpapi.com/search.json?{urlencode(params)}"
    
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(search_url)
            
            if response.status_code == 200:
                data = response.json()
                prices = []
                
                # Check shopping results
                if "shopping_results" in data:
                    for item in data["shopping_results"][:5]:
                        p = float(item.get("extracted_price", 0))
                        if p == 0 and "price" in item:
                            p = _extract_price_from_text(item["price"])
                        if p and 5000 < p < 300000:
                            prices.append(p)
                                
                # If shopping fails, try a regular organic search
                if not prices:
                    params.pop("tbm")  # Remove shopping tab
                    search_url = f"https://serpapi.com/search.json?{urlencode(params)}"
                    response = await client.get(search_url)
                    data = response.json()
                    
                    if "organic_results" in data:
                        for item in data["organic_results"]:
                            # Look in rich snippets
                            if "rich_snippet" in item and "top" in item["rich_snippet"] and "extensions" in item["rich_snippet"]["top"]:
                                for ext in item["rich_snippet"]["top"]["extensions"]:
                                    p = _extract_price_from_text(ext)
                                    if p and 5000 < p < 300000:
                                        prices.append(p)
                            
                            # Fallback to snippet text
                            p_snippet = _extract_price_from_text(item.get("snippet", ""))
                            if p_snippet and 5000 < p_snippet < 300000:
                                prices.append(p_snippet)

                if prices:
                    from collections import Counter
                    counter = Counter(prices)
                    best_price = counter.most_common(1)[0][0]
                    logger.info(f"  🌐 SerpApi result for '{product_name}': ₹{best_price:,.0f}")
                    return best_price
            else:
                logger.warning(f"  ⚠️ SerpApi error: HTTP {response.status_code}")
                
    except Exception as e:
        logger.debug(f"  SerpApi search fallback failed: {e}")

    return None


# ============================================================================
# UNIFIED SCRAPE FUNCTION
# ============================================================================

async def scrape_url(url: str, product_name: str = "") -> Optional[Dict]:
    """
    Scrape a single URL using HTTP with anti-bot evasion.
    Falls back to Google search if direct scraping fails.
    """
    platform = _platform_from_url(url)
    logger.info(f"  🔍 Scraping [{platform}]: {url[:80]}...")

    # Choose headers and extractor
    if platform == "Amazon":
        headers = _get_amazon_headers()
        extractor = extract_amazon_price
    elif platform == "Flipkart":
        headers = _get_flipkart_headers()
        extractor = extract_flipkart_price
    else:
        _record_error(url, "Unsupported platform")
        return None

    # Attempt 1: Direct HTTP scrape
    html = await _http_fetch(url, headers, retries=3)
    if html:
        soup = BeautifulSoup(html, 'html.parser')
        price = extractor(soup)
        if price:
            logger.info(f"  ✅ [{platform}] Price extracted (direct): ₹{price:,.0f}")
            return {"platform": platform.lower(), "price": price, "url": url, "method": "direct_http"}
        else:
            logger.warning(f"  ⚠️ [{platform}] Got HTML ({len(html)} chars) but couldn't extract price")
            _record_error(url, f"Got HTML but no price found (page may be CAPTCHA or different layout)")

    # Attempt 2: Google search fallback
    if product_name:
        logger.info(f"  🌐 Trying Google search fallback for '{product_name}' on {platform}...")
        price = await _google_price_search(product_name, platform.lower())
        if price:
            logger.info(f"  ✅ [{platform}] Price from Google search: ₹{price:,.0f}")
            return {"platform": platform.lower(), "price": price, "url": url, "method": "google_search"}

    return None


# ============================================================================
# BATCH SCRAPING
# ============================================================================

async def scrape_competitors(competitor_urls: List[str], product_name: str = "") -> List[Dict]:
    """Scrape multiple competitor URLs sequentially (to avoid rate limiting)."""
    results = []
    for url in competitor_urls:
        result = await scrape_url(url, product_name)
        if result:
            results.append(result)
        # Small delay between URLs
        await asyncio.sleep(random.uniform(1, 2))
    return results


# ============================================================================
# PUBLIC API
# ============================================================================

def validate_prices(prices: List[float]) -> List[float]:
    """Validate prices against sanity checks."""
    return [p for p in prices if p and 100 < p < 500000]


async def get_competitor_prices_async(competitor_urls: List[str], product_name: str = "") -> List[float]:
    """
    Main entry point: scrape URLs and return validated prices.
    Populates scrape_errors for the scraper_agent to surface.
    """
    global _scrape_errors
    _scrape_errors = []  # Reset for this run

    results = await scrape_competitors(competitor_urls, product_name)
    prices = [item["price"] for item in results if item and item.get("price")]

    logger.info(f"  📊 Raw prices collected: {prices}")
    validated = validate_prices(prices)
    logger.info(f"  📊 Validated prices: {validated}")

    return validated
