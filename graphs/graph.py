from langgraph.graph import StateGraph
import logging
import asyncio
from typing import Dict, Any

from graphs.nodes import scraper_node, pricing_node, auditor_node, apply_price_node
from graphs.state import PricingState

logger = logging.getLogger(__name__)

builder = StateGraph(PricingState)

# Add the three agent nodes + final output node
builder.add_node("scraper", scraper_node)
builder.add_node("pricing", pricing_node)
builder.add_node("auditor", auditor_node)
builder.add_node("apply", apply_price_node) 

builder.set_entry_point("scraper")

# Linear pipeline: scraper → pricing → auditor → apply
builder.add_edge("scraper", "pricing")
builder.add_edge("pricing", "auditor")
builder.add_edge("auditor", "apply")
builder.add_edge("apply", "__end__")

graph = builder.compile()


async def run_pricing_workflow_async(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute the complete pricing workflow with full logging (ASYNC VERSION).
    Uses ainvoke() to properly handle async nodes.
    """
    logger.info("\n" + "#"*80)
    logger.info("# 🚀 DYNAMIC PRICING WORKFLOW STARTED")
    logger.info(f"# Product: {state.get('product_name', 'Unknown')}")
    logger.info(f"# Cost: ₹{state.get('cost_price', 0):.2f}")
    logger.info("#"*80 + "\n")
    
    # Use ainvoke() for async nodes
    result = await graph.ainvoke(state)
    
    logger.info("\n" + "#"*80)
    logger.info("# 📊 FINAL RESULTS")
    logger.info("#"*80)
    logger.info(f"Suggested Price: ₹{result.get('suggested_price', 0):.2f}")
    logger.info(f"Final Price: ₹{result.get('final_price', 0):.2f}")
    logger.info(f"Status: {result.get('status', 'UNKNOWN')}")
    logger.info(f"Decision: {result.get('auditor_decision', 'UNKNOWN')}")
    logger.info("#"*80 + "\n")
    
    return result


def run_pricing_workflow(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute the complete pricing workflow (SYNC WRAPPER).
    Bridges sync/async gap using asyncio.run().
    """
    # Use asyncio.run() to run async function from sync context
    return asyncio.run(run_pricing_workflow_async(state))
