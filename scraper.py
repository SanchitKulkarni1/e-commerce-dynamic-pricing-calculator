import asyncio
from playwright.async_api import async_playwright, Browser, Page
from bs4 import BeautifulSoup
from typing import Dict, List, Optional
import logging
import random

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EcommerceScraper:
    """
    Web scraper for collecting product data from e-commerce platforms using Playwright.
    Handles JavaScript-rendered content with anti-bot measures.
    
    Collects: Price points, Discount patterns, Stock availability, Rating signals
    """
    
    def __init__(self, headless: bool = True, timeout: int = 30000):
        self.headless = headless
        self.timeout = timeout
        self.browser: Optional[Browser] = None
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ]
    
    async def _get_page(self) -> Page:
        """Get a new browser page with anti-bot measures"""
        if not self.browser:
            playwright = await async_playwright().start()
            self.browser = await playwright.chromium.launch(
                headless=self.headless,
                args=["--disable-blink-features=AutomationControlled"]
            )
        
        page = await self.browser.new_page(
            user_agent=random.choice(self.user_agents),
            viewport={"width": 1280, "height": 720}
        )
        await page.set_extra_http_headers({
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
        })
        return page
    
    async def close(self):
        """Close browser"""
        if self.browser:
            await self.browser.close()
    
    async def scrape_amazon(self, product_url: str) -> Dict:
        """Scrape product data from Amazon using Playwright"""
        page = None
        try:
            page = await self._get_page()
            
            # Random delay to avoid detection
            await asyncio.sleep(random.uniform(2, 5))
            
            # Navigate to product page
            await page.goto(product_url, wait_until="networkidle", timeout=self.timeout)
            
            # Wait for key elements to load
            await page.wait_for_load_state("domcontentloaded")
            
            # Get HTML content
            html = await page.content()
            soup = BeautifulSoup(html, 'html.parser')
            
            price = self._extract_amazon_price(soup)
            discount = self._extract_amazon_discount(soup)
            rating = self._extract_amazon_rating(soup)
            stock = self._extract_amazon_stock(soup)
            
            return {
                "platform": "amazon",
                "price": price,
                "discount": discount,
                "rating": rating,
                "stock_available": stock,
                "url": product_url
            }
        except Exception as e:
            logger.error(f"Error scraping Amazon: {e}")
            return None
        finally:
            if page:
                await page.close()
    
    async def scrape_flipkart(self, product_url: str) -> Dict:
        """Scrape product data from Flipkart using Playwright"""
        page = None
        try:
            page = await self._get_page()
            
            # Random delay to avoid detection
            await asyncio.sleep(random.uniform(2, 5))
            
            # Navigate to product page
            await page.goto(product_url, wait_until="networkidle", timeout=self.timeout)
            
            # Wait for key elements to load
            await page.wait_for_load_state("domcontentloaded")
            
            # Get HTML content
            html = await page.content()
            soup = BeautifulSoup(html, 'html.parser')
            
            price = self._extract_flipkart_price(soup)
            discount = self._extract_flipkart_discount(soup)
            rating = self._extract_flipkart_rating(soup)
            stock = self._extract_flipkart_stock(soup)
            
            return {
                "platform": "flipkart",
                "price": price,
                "discount": discount,
                "rating": rating,
                "stock_available": stock,
                "url": product_url
            }
        except Exception as e:
            logger.error(f"Error scraping Flipkart: {e}")
            return None
        finally:
            if page:
                await page.close()
    
    async def scrape_myntra(self, product_url: str) -> Dict:
        """Scrape product data from Myntra using Playwright"""
        page = None
        try:
            page = await self._get_page()
            
            # Random delay to avoid detection
            await asyncio.sleep(random.uniform(2, 5))
            
            # Navigate to product page
            await page.goto(product_url, wait_until="networkidle", timeout=self.timeout)
            
            # Wait for key elements to load
            await page.wait_for_load_state("domcontentloaded")
            
            # Get HTML content
            html = await page.content()
            soup = BeautifulSoup(html, 'html.parser')
            
            price = self._extract_myntra_price(soup)
            discount = self._extract_myntra_discount(soup)
            rating = self._extract_myntra_rating(soup)
            stock = self._extract_myntra_stock(soup)
            
            return {
                "platform": "myntra",
                "price": price,
                "discount": discount,
                "rating": rating,
                "stock_available": stock,
                "url": product_url
            }
        except Exception as e:
            logger.error(f"Error scraping Myntra: {e}")
            return None
        finally:
            if page:
                await page.close()
    
    async def scrape_competitors(self, competitor_urls: List[str]) -> List[Dict]:
        """Scrape multiple competitor URLs concurrently with retry logic"""
        tasks = []
        
        for url in competitor_urls:
            if "amazon" in url:
                tasks.append(safe_scrape(self.scrape_amazon, url))
            elif "flipkart" in url:
                tasks.append(safe_scrape(self.scrape_flipkart, url))
            elif "myntra" in url:
                tasks.append(safe_scrape(self.scrape_myntra, url))
            else:
                logger.warning(f"Unknown platform for URL: {url}")
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return [r for r in results if isinstance(r, dict)]
    
    # Amazon extraction methods
    def _extract_amazon_price(self, soup: BeautifulSoup) -> float:
        """Extract price from Amazon product page"""
        try:
            price_elem = soup.find("span", {"class": "a-price-whole"})
            if price_elem:
                price_text = price_elem.get_text().replace("₹", "").replace(",", "").strip()
                return float(price_text.split(".")[0])
        except:
            pass
        return None
    
    def _extract_amazon_discount(self, soup: BeautifulSoup) -> float:
        """Extract discount percentage from Amazon"""
        try:
            discount_elem = soup.find("span", {"class": "a-badge-label"})
            if discount_elem:
                discount_text = discount_elem.get_text().replace("%", "").strip()
                return float(discount_text)
        except:
            pass
        return 0
    
    def _extract_amazon_rating(self, soup: BeautifulSoup) -> float:
        """Extract rating from Amazon"""
        try:
            rating_elem = soup.find("span", {"class": "a-icon-star"})
            if rating_elem:
                rating_text = rating_elem.get_text().split()[0]
                return float(rating_text)
        except:
            pass
        return 0
    
    def _extract_amazon_stock(self, soup: BeautifulSoup) -> bool:
        """Check stock availability on Amazon"""
        try:
            stock_elem = soup.find("span", {"class": "a-size-base"})
            if stock_elem and "In Stock" in stock_elem.get_text():
                return True
        except:
            pass
        return False
    
    # Flipkart extraction methods
    def _extract_flipkart_price(self, soup: BeautifulSoup) -> float:
        """Extract price from Flipkart product page"""
        try:
            price_elem = soup.find("div", {"class": "_30jeq3"})
            if price_elem:
                price_text = price_elem.get_text().replace("₹", "").replace(",", "").strip()
                return float(price_text)
        except:
            pass
        return None
    
    def _extract_flipkart_discount(self, soup: BeautifulSoup) -> float:
        """Extract discount percentage from Flipkart"""
        try:
            discount_elem = soup.find("span", {"class": "_3Ay6Sb"})
            if discount_elem:
                discount_text = discount_elem.get_text().replace("%", "").replace("off", "").strip()
                return float(discount_text)
        except:
            pass
        return 0
    
    def _extract_flipkart_rating(self, soup: BeautifulSoup) -> float:
        """Extract rating from Flipkart"""
        try:
            rating_elem = soup.find("div", {"class": "_1kPqSd"})
            if rating_elem:
                rating_text = rating_elem.get_text().split()[0]
                return float(rating_text)
        except:
            pass
        return 0
    
    def _extract_flipkart_stock(self, soup: BeautifulSoup) -> bool:
        """Check stock availability on Flipkart"""
        try:
            stock_elem = soup.find("button", {"class": "_2KpZ6l"})
            if stock_elem and "out of stock" not in stock_elem.get_text().lower():
                return True
        except:
            pass
        return False
    
    # Myntra extraction methods
    def _extract_myntra_price(self, soup: BeautifulSoup) -> float:
        """Extract price from Myntra product page"""
        try:
            price_elem = soup.find("span", {"class": "productCardPrice"})
            if price_elem:
                price_text = price_elem.get_text().replace("₹", "").replace(",", "").strip()
                return float(price_text)
        except:
            pass
        return None
    
    def _extract_myntra_discount(self, soup: BeautifulSoup) -> float:
        """Extract discount percentage from Myntra"""
        try:
            discount_elem = soup.find("span", {"class": "discountPercentage"})
            if discount_elem:
                discount_text = discount_elem.get_text().replace("%", "").replace("off", "").strip()
                return float(discount_text)
        except:
            pass
        return 0
    
    def _extract_myntra_rating(self, soup: BeautifulSoup) -> float:
        """Extract rating from Myntra"""
        try:
            rating_elem = soup.find("div", {"class": "ratingRow"})
            if rating_elem:
                rating_text = rating_elem.get_text().split()[0]
                return float(rating_text)
        except:
            pass
        return 0
    
    def _extract_myntra_stock(self, soup: BeautifulSoup) -> bool:
        """Check stock availability on Myntra"""
        try:
            stock_elem = soup.find("button", {"class": "productAddButton"})
            if stock_elem and "add to bag" in stock_elem.get_text().lower():
                return True
        except:
            pass
        return False


# Retry wrapper for robust scraping
async def safe_scrape(func, url: str, retries: int = 3) -> Optional[Dict]:
    """Wrap scraping functions with retry logic and validation"""
    for attempt in range(retries):
        try:
            result = await func(url)
            if result and result.get("price"):
                return result
        except Exception as e:
            logger.debug(f"Attempt {attempt + 1}/{retries} failed for {url}: {e}")
        
        if attempt < retries - 1:
            await asyncio.sleep(2)
    
    return None


# Price validation helper
def validate_prices(prices: List[float]) -> List[float]:
    """Validate prices against sanity checks"""
    clean = []
    for p in prices:
        if p and 100 < p < 100000:  # Basic sanity check for Indian e-commerce
            clean.append(p)
    return clean


# Helper function to extract prices from competitor URLs
async def get_competitor_prices_async(competitor_urls: List[str]) -> List[float]:
    """Async helper to extract and validate prices from competitor URLs (use in nodes.py)"""
    scraper = EcommerceScraper()
    try:
        results = await scraper.scrape_competitors(competitor_urls)
        prices = [item["price"] for item in results if item and item.get("price")]
        return validate_prices(prices)
    finally:
        await scraper.close()
