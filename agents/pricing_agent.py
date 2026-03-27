"""
Pricing Agent: Applies pricing logic, considers constraints, suggests optimal price.
"""
import logging
from graphs.state import PricingState

logger = logging.getLogger(__name__)


def pricing_agent(state: PricingState):
    """
    Applies pricing logic, considers constraints, suggests optimal price.
    Strategy: Stay competitive but maintain healthy margins.
    """
    cost = state.get("cost_price", 0)
    prices = state.get("competitor_prices", [])
    
    constraints = []
    
    # Fallback if no competitor data
    if not prices:
        suggested = cost * 1.3  # 30% margin fallback
        constraints.append("No competitor data - using fallback margin (30%)")
        rationale = f"Insufficient market data. Applying default 30% margin: ₹{suggested:.2f}"
    else:
        min_comp = min(prices)
        max_comp = max(prices)
        avg_comp = sum(prices) / len(prices)
        
        # Strategy: Stay competitive but maintain margin
        base_margin = cost * 1.2  # 20% minimum margin
        
        suggested = min(base_margin, avg_comp * 0.95)  # Undercut competitors slightly
        
        constraints.append(f"Margin constraint: {(suggested/cost - 1)*100:.1f}%")
        constraints.append(f"Competitor range: ₹{min_comp:.2f} - ₹{max_comp:.2f}")
        
        rationale = (
            f"Market avg: ₹{avg_comp:.2f}. "
            f"Suggested: ₹{suggested:.2f} (5% undercut). "
            f"Maintains {(suggested/cost - 1)*100:.1f}% margin."
        )
    
    state["suggested_price"] = suggested
    state["pricing_rationale"] = rationale
    state["constraints_applied"] = constraints
    
    # Logging
    logger.info("\n" + "="*80)
    logger.info("PHASE 2: PRICING AGENT")
    logger.info("="*80)
    logger.info(f"Cost Price: ₹{cost:.2f}")
    logger.info(f"Competitor Prices: {prices}")
    logger.info(f"Suggested Price: ₹{suggested:.2f}")
    margin_str = f"Margin: {(suggested/cost - 1)*100:.1f}%" if cost > 0 else "Margin: N/A"
    logger.info(margin_str)
    for constraint in constraints:
        logger.info(f"  • {constraint}")
    logger.info(f"Rationale: {rationale}")
    logger.info("="*80 + "\n")
    
    return state
