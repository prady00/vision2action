import re
import logging
from typing import Tuple

logger = logging.getLogger(__name__)

# Action patterns with priority (higher priority first)
ACTION_PATTERNS = [
    (r'\bescalate\b', 'escalate_to_human', 4),
    (r'\balert\b', 'raise_alert', 3),
    (r'\blog\b', 'log_event', 2),
    (r'\ballow\b', 'allow_access', 1),
    # Alternative phrasings
    (r'\bhuman\s+review\b', 'escalate_to_human', 4),
    (r'\braise\s+alert\b', 'raise_alert', 3),
    (r'\brecord\b|\bmonitor\b', 'log_event', 2),
    (r'\bgrant\s+access\b|\bproceed\b', 'allow_access', 1),
]

def extract_risk_level(llm_output: str) -> str:
    """Extract risk level from LLM output."""
    risk_patterns = [
        (r'\bhigh\s+risk\b|\brisk\s+level:\s*high\b', 'HIGH'),
        (r'\bmedium\s+risk\b|\brisk\s+level:\s*medium\b', 'MEDIUM'),
        (r'\blow\s+risk\b|\brisk\s+level:\s*low\b', 'LOW'),
    ]
    
    output_lower = llm_output.lower()
    for pattern, risk_level in risk_patterns:
        if re.search(pattern, output_lower):
            return risk_level
    
    return 'UNKNOWN'

def plan_action(llm_output: str) -> Tuple[str, str, float]:
    """
    Plan action based on LLM output with improved pattern matching.
    
    Returns:
        Tuple of (action, risk_level, confidence)
    """
    if not llm_output or len(llm_output.strip()) == 0:
        logger.warning("Empty LLM output provided")
        return "uncertain_action", "UNKNOWN", 0.0
    
    llm_output_lower = llm_output.lower()
    logger.info(f"Planning action for output: {llm_output[:100]}...")
    
    # Extract risk level
    risk_level = extract_risk_level(llm_output)
    
    # Find best matching action
    best_action = "uncertain_action"
    best_priority = 0
    action_confidence = 0.0
    
    for pattern, action, priority in ACTION_PATTERNS:
        matches = re.findall(pattern, llm_output_lower)
        if matches:
            # Calculate confidence based on number of matches and pattern priority
            match_confidence = min(0.9, len(matches) * 0.3 + priority * 0.1)
            
            if priority > best_priority or (priority == best_priority and match_confidence > action_confidence):
                best_action = action
                best_priority = priority
                action_confidence = match_confidence
                logger.info(f"Found action '{action}' with confidence {match_confidence:.2f}")
    
    # Risk-based overrides for safety
    if risk_level == 'HIGH' and best_action == 'allow_access':
        logger.warning("High risk detected, overriding ALLOW with ESCALATE")
        best_action = 'escalate_to_human'
        action_confidence = min(0.95, action_confidence + 0.2)
    
    # If no clear action found, default based on risk level
    if best_action == "uncertain_action":
        if risk_level == 'HIGH':
            best_action = 'escalate_to_human'
            action_confidence = 0.6
        elif risk_level == 'MEDIUM':
            best_action = 'raise_alert'
            action_confidence = 0.5
        elif risk_level == 'LOW':
            best_action = 'log_event'
            action_confidence = 0.4
        else:
            action_confidence = 0.1
    
    logger.info(f"Final action: {best_action}, risk: {risk_level}, confidence: {action_confidence:.2f}")
    return best_action, risk_level, action_confidence
