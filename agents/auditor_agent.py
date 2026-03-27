"""
Auditor Agent: MOST IMPORTANT
Checks for anomalies, risk, and confidence.
Makes FINAL decision: APPROVE / REJECT / ESCALATE
"""
import logging
import google as genai
from graphs.state import PricingState

logger = logging.getLogger(__name__)

# Configure Google GenAI
genai.configure(api_key="your-api-key-here")
model = genai.GenerativeModel("gemini-pro")


async def auditor_agent(state: PricingState):
    """
    Checks for anomalies, risk, and confidence.
    Makes FINAL decision: APPROVE / REJECT / ESCALATE
    
    Risk Factors Evaluated:
    - Data confidence score
    - Number of pricing samples
    - Margin health
    - Detected anomalies
    """
    cost = state.get("cost_price", 0)
    suggested = state.get("suggested_price", 0)
    confidence = state.get("price_confidence", 0.0)
    anomalies = state.get("anomalies_detected", [])
    prices = state.get("competitor_prices", [])
    
    risk_factors = []
    risk_score = 0.0
    decision = "ESCALATE"  # Default to safe option
    
    # Risk Assessment
    
    # 1. Data Confidence Risk
    if confidence < 0.5:
        risk_factors.append(f"Low data confidence ({confidence:.1%})")
        risk_score += 0.3
    elif confidence < 0.8:
        risk_factors.append(f"Medium data confidence ({confidence:.1%})")
        risk_score += 0.15
    
    # 2. Insufficient Data Risk
    if len(prices) < 2:
        risk_factors.append(f"Insufficient pricing samples ({len(prices)} sources)")
        risk_score += 0.25
    
    # 3. Margin Risk
    margin_pct = (suggested / cost - 1) * 100 if cost > 0 else 0
    if margin_pct < 5:
        risk_factors.append(f"Thin margin ({margin_pct:.1f}%)")
        risk_score += 0.2
    elif margin_pct > 100:
        risk_factors.append(f"Aggressive margin ({margin_pct:.1f}%)")
        risk_score += 0.15
    
    # 4. Anomalies Risk
    if anomalies:
        risk_factors.append(f"Anomalies detected: {len(anomalies)}")
        risk_score += 0.1 * len(anomalies)
    
    # Cap risk score
    risk_score = min(1.0, risk_score)
    
    # Decision Making with LLM Judgment
    
    audit_prompt = f"""
    PRICING AUDIT REQUEST
    
    Product: {state.get('product_name', 'Unknown')}
    Cost: ₹{cost:.2f}
    Suggested Price: ₹{suggested:.2f}
    Margin: {margin_pct:.1f}%
    
    Market Data:
    - Confidence: {confidence:.1%}
    - Competitor Prices: {prices}
    - Anomalies: {anomalies}
    
    Risk Score: {risk_score:.1f}/1.0
    
    Decide APPROVE, REJECT, or ESCALATE. Explain briefly.
    """
    
    response = model.generate_content(audit_prompt)
    llm_output = response.text
    
    # Parse LLM decision
    if "APPROVE" in llm_output:
        decision = "APPROVE" if risk_score < 0.6 else "ESCALATE"
    elif "REJECT" in llm_output:
        decision = "REJECT"
    else:
        decision = "ESCALATE"
    
    state["auditor_decision"] = decision
    state["auditor_reasoning"] = llm_output
    state["risk_score"] = risk_score
    state["risk_factors"] = risk_factors
    
    # Logging
    logger.info("\n" + "="*80)
    logger.info("PHASE 3: AUDITOR AGENT (CRITICAL DECISION)")
    logger.info("="*80)
    logger.info(f"Product: {state.get('product_name', 'Unknown')}")
    logger.info(f"Cost: ₹{cost:.2f} | Suggested: ₹{suggested:.2f} | Margin: {margin_pct:.1f}%")
    logger.info(f"Data Confidence: {confidence:.1%}")
    logger.info(f"Risk Score: {risk_score:.2f}/1.0")
    if risk_factors:
        logger.warning("Risk Factors:")
        for factor in risk_factors:
            logger.warning(f"  ⚠️  {factor}")
    logger.info(f"Decision: {decision}")
    logger.info(f"Reasoning:\n{llm_output}")
    logger.info("="*80 + "\n")
    
    return state
