from langgraph.graph import StateGraph

from graphs.nodes import ai_node, decision_node, pricing_node, scrape_node, validate_node, apply_price_node
from graphs.state import PricingState

builder = StateGraph(PricingState)

builder.add_node("scrape", scrape_node)
builder.add_node("validate", validate_node)
builder.add_node("pricing", pricing_node)
builder.add_node("ai", ai_node)
builder.add_node("decision", decision_node)
builder.add_node("apply", apply_price_node) 

builder.set_entry_point("scrape")

builder.add_edge("scrape", "validate")
builder.add_edge("validate", "pricing")
builder.add_edge("pricing", "ai")
builder.add_edge("ai", "decision")

# branching
def route(state):
    return "apply" if state["status"] == "APPROVED" else "__end__"

builder.add_conditional_edges("decision", route)

builder.add_edge("apply", "__end__")

graph = builder.compile()
result = graph.invoke()
