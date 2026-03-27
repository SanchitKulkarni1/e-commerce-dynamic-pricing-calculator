"""
Pricing Agent: Applies pricing logic with multiple strategies.
Strategies: competitive, cost_plus, penetration, premium, time_decay.
Considers constraints and suggests optimal price.
"""
import logging
from graphs.state import PricingState

logger = logging.getLogger(__name__)

# ============================================================================
# PRICING STRATEGIES
# ============================================================================


def _strategy_competitive(cost: float, prices: list, rules: dict) -> tuple:
    """
    Competitive pricing: Undercut average competitor price.
    Best when: you have good competitor data and want to win on price.
    """
    if not prices:
        return _strategy_cost_plus(cost, prices, rules)

    avg_comp = sum(prices) / len(prices)
    min_comp = min(prices)
    max_comp = max(prices)
    undercut_pct = rules.get("competitor_undercut_percent", 5) / 100

    # Undercut average by configured %
    suggested = avg_comp * (1 - undercut_pct)

    # Enforce minimum margin
    min_margin = rules.get("min_margin_percent", 5) / 100
    floor_price = cost * (1 + min_margin)
    if suggested < floor_price:
        suggested = floor_price

    margin_pct = (suggested / cost - 1) * 100 if cost > 0 else 0
    constraints = [
        f"Strategy: Competitive (undercut {undercut_pct:.0%})",
        f"Competitor range: ₹{min_comp:,.0f} – ₹{max_comp:,.0f}",
        f"Margin: {margin_pct:.1f}%",
    ]
    rationale = (
        f"Market avg ₹{avg_comp:,.0f}. Undercutting by {undercut_pct:.0%} → ₹{suggested:,.0f}. "
        f"Maintains {margin_pct:.1f}% margin over cost."
    )
    return suggested, constraints, rationale


def _strategy_cost_plus(cost: float, prices: list, rules: dict) -> tuple:
    """
    Cost-plus pricing: Apply fixed margin on cost.
    Best when: no competitor data, or for guaranteed margin.
    """
    target_margin = rules.get("cost_plus_margin_percent", 30) / 100
    suggested = cost * (1 + target_margin)

    constraints = [
        f"Strategy: Cost-Plus ({target_margin:.0%} margin)",
    ]
    if prices:
        avg_comp = sum(prices) / len(prices)
        diff_pct = (suggested / avg_comp - 1) * 100
        constraints.append(f"vs. market avg: {diff_pct:+.1f}%")
        rationale = f"Cost ₹{cost:,.0f} + {target_margin:.0%} margin → ₹{suggested:,.0f}. Market avg ₹{avg_comp:,.0f} ({diff_pct:+.1f}%)."
    else:
        rationale = f"Cost ₹{cost:,.0f} + {target_margin:.0%} margin → ₹{suggested:,.0f}. No competitor data — using fixed margin."

    return suggested, constraints, rationale


def _strategy_penetration(cost: float, prices: list, rules: dict) -> tuple:
    """
    Penetration pricing: Aggressive low price to gain market share.
    Best when: entering a new market or launching a product.
    """
    min_margin = rules.get("min_margin_percent", 5) / 100

    if prices:
        min_comp = min(prices)
        # Go 10% below the cheapest competitor, but respect min margin
        suggested = min_comp * 0.90
        floor = cost * (1 + min_margin)
        if suggested < floor:
            suggested = floor
            constraints = [
                f"Strategy: Penetration (floored at {min_margin:.0%} margin)",
                f"Cheapest competitor: ₹{min_comp:,.0f}",
            ]
        else:
            constraints = [
                f"Strategy: Penetration (10% below cheapest)",
                f"Cheapest competitor: ₹{min_comp:,.0f}",
            ]
    else:
        # Without competitor data, use minimal margin
        suggested = cost * (1 + min_margin)
        constraints = [f"Strategy: Penetration (min margin {min_margin:.0%}, no competitor data)"]

    margin_pct = (suggested / cost - 1) * 100 if cost > 0 else 0
    constraints.append(f"Margin: {margin_pct:.1f}%")
    rationale = f"Penetration pricing → ₹{suggested:,.0f} ({margin_pct:.1f}% margin). Aggressive pricing for market share."

    return suggested, constraints, rationale


def _strategy_premium(cost: float, prices: list, rules: dict) -> tuple:
    """
    Premium/Skimming pricing: Position at or above market max.
    Best when: product has strong brand or unique features.
    """
    max_margin = rules.get("max_margin_percent", 100) / 100

    if prices:
        max_comp = max(prices)
        avg_comp = sum(prices) / len(prices)
        # Price at 10% above market average, capped at max margin
        suggested = avg_comp * 1.10
        ceiling = cost * (1 + max_margin)
        if suggested > ceiling:
            suggested = ceiling

        constraints = [
            f"Strategy: Premium (10% above avg)",
            f"Market max: ₹{max_comp:,.0f}",
        ]
    else:
        # Without data, use 50% margin
        suggested = cost * 1.50
        ceiling = cost * (1 + max_margin)
        if suggested > ceiling:
            suggested = ceiling
        constraints = [f"Strategy: Premium (50% margin, no competitor data)"]

    margin_pct = (suggested / cost - 1) * 100 if cost > 0 else 0
    constraints.append(f"Margin: {margin_pct:.1f}%")
    rationale = f"Premium positioning → ₹{suggested:,.0f} ({margin_pct:.1f}% margin). Positioned above market for value perception."

    return suggested, constraints, rationale


def _strategy_time_decay(cost: float, prices: list, rules: dict) -> tuple:
    """
    Time-decay pricing: Start high, reduce price over time.
    Uses a decay factor based on days since listing.
    Best when: selling tech/fashion products with declining value.
    """
    # Without actual listing date, use cost-plus with a note
    # In production, you'd pass days_since_listing in state
    base_margin = 0.40  # Start with 40% margin
    decay_rate = 0.02  # 2% decay per cycle
    cycles = rules.get("decay_cycles_elapsed", 0)

    effective_margin = max(0.05, base_margin - (decay_rate * cycles))
    suggested = cost * (1 + effective_margin)

    if prices:
        avg_comp = sum(prices) / len(prices)
        # Don't go above market if decaying
        if suggested > avg_comp and cycles > 0:
            suggested = avg_comp * 0.98

    constraints = [
        f"Strategy: Time-Decay (cycle {cycles}, margin {effective_margin:.0%})",
    ]
    margin_pct = (suggested / cost - 1) * 100 if cost > 0 else 0
    constraints.append(f"Effective margin: {margin_pct:.1f}%")
    rationale = f"Time-decay pricing (cycle {cycles}) → ₹{suggested:,.0f}. Margin decays {decay_rate:.0%}/cycle from {base_margin:.0%}."

    return suggested, constraints, rationale


# ============================================================================
# STRATEGY DISPATCHER
# ============================================================================

STRATEGIES = {
    "competitive": _strategy_competitive,
    "cost_plus": _strategy_cost_plus,
    "penetration": _strategy_penetration,
    "premium": _strategy_premium,
    "time_decay": _strategy_time_decay,
}


def pricing_agent(state: PricingState):
    """
    Applies pricing logic with strategy selection.
    Strategy comes from state['pricing_strategy'] (default: 'competitive').
    """
    cost = state.get("cost_price", 0)
    prices = state.get("competitor_prices", [])
    strategy_name = state.get("pricing_strategy", "competitive")

    # Get pricing rules from default config
    rules = {
        "min_margin_percent": 5,
        "max_margin_percent": 100,
        "competitor_undercut_percent": 5,
        "cost_plus_margin_percent": 30,
        "decay_cycles_elapsed": 0,
    }

    # Select strategy
    strategy_fn = STRATEGIES.get(strategy_name, _strategy_competitive)
    if strategy_name not in STRATEGIES:
        logger.warning(f"Unknown strategy '{strategy_name}' — defaulting to competitive")
        strategy_name = "competitive"

    suggested, constraints, rationale = strategy_fn(cost, prices, rules)

    state["suggested_price"] = round(suggested, 2)
    state["pricing_rationale"] = rationale
    state["constraints_applied"] = constraints

    # Logging
    logger.info("\n" + "=" * 80)
    logger.info("PHASE 2: PRICING AGENT")
    logger.info("=" * 80)
    logger.info(f"Strategy: {strategy_name.upper()}")
    logger.info(f"Cost Price: ₹{cost:,.2f}")
    logger.info(f"Competitor Prices: {prices}")
    logger.info(f"Suggested Price: ₹{suggested:,.2f}")
    margin_str = f"Margin: {(suggested / cost - 1) * 100:.1f}%" if cost > 0 else "Margin: N/A"
    logger.info(margin_str)
    for constraint in constraints:
        logger.info(f"  • {constraint}")
    logger.info(f"Rationale: {rationale}")
    logger.info("=" * 80 + "\n")

    return state
