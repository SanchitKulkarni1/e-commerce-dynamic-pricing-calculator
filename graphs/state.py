from typing import TypedDict, List, Optional

class PricingState(TypedDict, total=False):
    # Input
    product_id: int
    product_name: str
    cost_price: float
    competitor_urls: List[str]
    
    # Scraper Agent Output
    competitor_prices: List[float]
    price_confidence: float  # 0-1 confidence score
    anomalies_detected: List[str]  # outliers, missing data, etc.
    scraper_remarks: str
    
    # Pricing Agent Output
    suggested_price: float
    pricing_rationale: str
    constraints_applied: List[str]  # e.g., "min_margin_20%", "competitor_undercut"
    
    # Auditor Agent Output
    auditor_decision: str  # APPROVE / REJECT / ESCALATE
    auditor_reasoning: str
    risk_score: float  # 0-1 (0=safe, 1=risky)
    risk_factors: List[str]
    
    # Final Output
    final_price: float
    status: str  # APPROVED / ESCALATED / FAILED