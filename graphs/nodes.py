import google as genai
from .state import PricingState

# Configure Google GenAI
genai.configure(api_key="your-api-key-here")  # Set GOOGLE_API_KEY env variable
model = genai.GenerativeModel("gemini-pro")

# scape information
def scrape_node(state: PricingState):
    # fetch competitor prices
    prices = [2500, 2700, 2300]  # replace with scraper
    
    state["competitor_prices"] = prices
    return state

# validate info
def validate_node(state: PricingState):
    prices = state["competitor_prices"]
    
    if not prices:
        state["status"] = "FAILED"
        return state
    
    # remove outliers
    state["competitor_prices"] = [
        p for p in prices if p > 0
    ]
    
    return state

# pricing engine
def pricing_node(state: PricingState):
    cost = state["cost_price"]
    comp_prices = state["competitor_prices"]
    
    base = cost * 1.2
    comp = min(comp_prices)
    
    suggested = min(base, comp)
    
    state["suggested_price"] = suggested
    return state

# AI Decision

def ai_node(state: PricingState):
    prompt = f"""
    Product: {state['product_name']}
    Cost: {state['cost_price']}
    Competitors: {state['competitor_prices']}
    Suggested Price: {state['suggested_price']}
    
    Decide:
    - APPROVE or REJECT
    - Reason
    """
    
    response = model.generate_content(prompt)
    
    # naive parsing (improve later)
    state["ai_decision"] = "APPROVE" if "APPROVE" in response.text else "REJECT"
    state["reason"] = response.text
    
    return state

# decision nodedef
def decision_node(state: PricingState):
    if state["ai_decision"] == "APPROVE":
        state["status"] = "APPROVED"
    else:
        state["status"] = "ESCALATED"
    
    return state

# apply price node
def apply_price_node(state: PricingState):
    if state["status"] == "APPROVED":
        state["final_price"] = state["suggested_price"]
    else:
        state["final_price"] = state["cost_price"]  # fallback
    
    return state