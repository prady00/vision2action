import os
import logging
from typing import Dict, Any
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Configuration
DEFAULT_CONFIDENCE_THRESHOLD = 0.7
HIGH_RISK_THRESHOLD = 0.85
SECURITY_ESCALATION_KEYWORDS = [
    'weapon', 'violence', 'threat', 'suspicious', 'unauthorized', 
    'intrusion', 'breach', 'danger', 'emergency'
]

def check_confidence_and_fallback(
    llm_confidence: float, 
    action: str, 
    risk_level: str = "UNKNOWN",
    action_confidence: float = 0.0,
    threshold: float = None
) -> Dict[str, Any]:
    """
    Enhanced safeguard system with multiple checks.
    
    Returns:
        Dictionary containing final decision and reasoning
    """
    if threshold is None:
        threshold = float(os.getenv("CONFIDENCE_THRESHOLD", DEFAULT_CONFIDENCE_THRESHOLD))
    
    logger.info(f"Safeguard check - LLM confidence: {llm_confidence:.2f}, Action: {action}, Risk: {risk_level}")
    
    decision = {
        "action": action,
        "confidence": llm_confidence,
        "action_confidence": action_confidence,
        "risk_level": risk_level,
        "escalated": False,
        "reason": "Proceeding as planned"
    }
    
    # Rule 1: Low overall confidence
    if llm_confidence < threshold:
        decision.update({
            "action": "escalate_to_human",
            "escalated": True,
            "reason": f"Low LLM confidence ({llm_confidence:.2f} < {threshold})"
        })
        logger.warning(f"Escalating due to low confidence: {llm_confidence:.2f}")
        return decision
    
    # Rule 2: Uncertain action
    if action == "uncertain_action":
        decision.update({
            "action": "escalate_to_human",
            "escalated": True,
            "reason": "Uncertain action classification"
        })
        logger.warning("Escalating due to uncertain action")
        return decision
    
    # Rule 3: High risk with allow action
    if risk_level == "HIGH" and action == "allow_access":
        decision.update({
            "action": "escalate_to_human",
            "escalated": True,
            "reason": "High risk scenario requires human review"
        })
        logger.warning("Escalating high-risk allow decision")
        return decision
    
    # Rule 4: Very high confidence required for high-risk scenarios
    if risk_level == "HIGH" and llm_confidence < HIGH_RISK_THRESHOLD:
        decision.update({
            "action": "escalate_to_human",
            "escalated": True,
            "reason": f"High risk requires higher confidence (got {llm_confidence:.2f}, need {HIGH_RISK_THRESHOLD})"
        })
        logger.warning("Escalating high-risk scenario with insufficient confidence")
        return decision
    
    # Rule 5: Action confidence too low
    if action_confidence < 0.3:
        decision.update({
            "action": "escalate_to_human",
            "escalated": True,
            "reason": f"Low action confidence ({action_confidence:.2f})"
        })
        logger.warning("Escalating due to low action confidence")
        return decision
    
    logger.info(f"Safeguards passed - proceeding with action: {action}")
    return decision

def check_security_keywords(text: str) -> bool:
    """Check if text contains security-related keywords that require escalation."""
    if not text:
        return False
    
    text_lower = text.lower()
    found_keywords = [keyword for keyword in SECURITY_ESCALATION_KEYWORDS if keyword in text_lower]
    
    if found_keywords:
        logger.warning(f"Security keywords found: {found_keywords}")
        return True
    
    return False

def validate_decision_chain(
    perception_confidence: float,
    llm_confidence: float,
    action: str,
    risk_level: str
) -> Dict[str, Any]:
    """Validate the entire decision chain for consistency."""
    issues = []
    
    # Check for inconsistencies
    if perception_confidence < 0.5 and llm_confidence > 0.8:
        issues.append("High LLM confidence despite poor image perception")
    
    if risk_level == "LOW" and action == "escalate_to_human":
        issues.append("Escalation recommended for low-risk scenario")
    
    if risk_level == "HIGH" and action == "allow_access":
        issues.append("Allow access for high-risk scenario")
    
    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "recommendation": "escalate_to_human" if issues else "proceed"
    }
