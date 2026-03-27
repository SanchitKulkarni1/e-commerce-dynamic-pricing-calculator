"""
Nodes that orchestrate the multi-agent pricing workflow.
Each agent's logic is imported from its own module for modularity.
"""
import logging
from .state import PricingState
from agents import scraper_agent as scraper_logic
from agents import pricing_agent as pricing_logic
from agents import auditor_agent as auditor_logic

logger = logging.getLogger(__name__)


# ============================================================================
# NODE 1: SCRAPER NODE
# ============================================================================
async def scraper_node(state: PricingState):
    """
    Wrapper for Scraper Agent.
    Gathers data, validates it, assigns confidence score.
    See: agents/scraper_agent.py
    """
    logger.info("🔄 Starting SCRAPER NODE...")
    state = await scraper_logic(state)
    return state


# ============================================================================
# NODE 2: PRICING NODE
# ============================================================================
def pricing_node(state: PricingState):
    """
    Wrapper for Pricing Agent.
    Applies pricing logic, considers constraints, suggests optimal price.
    See: agents/pricing_agent.py
    """
    logger.info("🔄 Starting PRICING NODE...")
    state = pricing_logic(state)
    return state


# ============================================================================
# NODE 3: AUDITOR NODE
# ============================================================================
async def auditor_node(state: PricingState):
    """
    Wrapper for Auditor Agent (MOST IMPORTANT).
    Checks anomalies, risk, and confidence.
    Makes FINAL decision: APPROVE / REJECT / ESCALATE
    See: agents/auditor_agent.py
    """
    logger.info("🔄 Starting AUDITOR NODE...")
    state = await auditor_logic(state)
    return state


# ============================================================================
# NODE 4: FINAL OUTPUT NODE
# ============================================================================
def apply_price_node(state: PricingState):
    """
    Apply auditor's decision to finalize price.
    """
    decision = state.get("auditor_decision", "ESCALATE")
    suggested = state.get("suggested_price", state.get("cost_price", 0))
    cost = state.get("cost_price", 0)
    
    if decision == "APPROVE":
        state["final_price"] = suggested
        state["status"] = "APPROVED"
    elif decision == "REJECT":
        state["final_price"] = cost  # Fallback to cost
        state["status"] = "FAILED"
    else:  # ESCALATE
        state["final_price"] = suggested  # Propose but flag for review
        state["status"] = "ESCALATED"
    
    # Logging
    logger.info("\n" + "="*80)
    logger.info("PHASE 4: APPLYING DECISION")
    logger.info("="*80)
    logger.info(f"Auditor Decision: {decision}")
    logger.info(f"Final Price: ₹{state['final_price']:.2f}")
    logger.info(f"Status: {state['status']}")
    logger.info("="*80 + "\n")
    logger.info("✅ WORKFLOW COMPLETE")
    logger.info("="*80 + "\n")
    
    return state