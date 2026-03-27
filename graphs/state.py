from typing import TypedDict, List

class PricingState(TypedDict):
    product_id: int
    product_name: str
    cost_price: float
    
    competitor_prices: List[float]
    suggested_price: float
    
    ai_decision: str
    reason: str
    
    final_price: float
    status: str  # APPROVED / ESCALATED / FAILED