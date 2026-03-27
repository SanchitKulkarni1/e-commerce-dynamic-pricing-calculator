"""
Example usage of the dynamic pricing workflow with logging enabled.
"""
import logging
import asyncio
from graphs.graph import run_pricing_workflow

# Configure logging to see all phases
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    """Run example pricing workflow"""
    
    # Sample product data
    state = {
        "product_id": 1,
        "product_name": "Premium Wireless Headphones",
        "cost_price": 5000.0,
        "competitor_urls": [
            "https://amazon.in/product/headphones-1",
            "https://flipkart.com/product/headphones-2",
            "https://myntra.com/product/headphones-3",
        ],
        # These will be populated by agents
        "competitor_prices": [],
        "price_confidence": 0.0,
        "anomalies_detected": [],
        "scraper_remarks": "",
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
    
    # Run the workflow
    result = run_pricing_workflow(state)
    
    # Print summary
    logger.info("\n" + "="*80)
    logger.info("WORKFLOW SUMMARY")
    logger.info("="*80)
    logger.info(f"Product: {result['product_name']}")
    logger.info(f"Cost Price: ₹{result['cost_price']:.2f}")
    logger.info(f"Suggested Price: ₹{result['suggested_price']:.2f}")
    logger.info(f"Final Price: ₹{result['final_price']:.2f}")
    logger.info(f"Status: {result['status']}")
    logger.info(f"Risk Score: {result['risk_score']:.2f}")
    logger.info("="*80 + "\n")


if __name__ == "__main__":
    main()
