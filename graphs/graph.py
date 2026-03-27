from langgraph.graph import StateGraph

from graphs.nodes import scraper_node, pricing_node, auditor_node, apply_price_node
from graphs.state import PricingState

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
