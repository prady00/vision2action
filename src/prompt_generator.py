from typing import Optional
import logging

logger = logging.getLogger(__name__)

def generate_prompt(caption: str, context: Optional[str] = None) -> str:
    """
    Generate a structured prompt for security analysis.
    
    Args:
        caption: Image description from vision model
        context: Optional additional context about the environment
    
    Returns:
        Formatted prompt for LLM reasoning
    """
    if not caption or len(caption.strip()) == 0:
        logger.warning("Empty or invalid caption provided")
        caption = "No image description available"
    
    base_prompt = f"""You are an AI security analyst. Analyze the following visual input and provide a security assessment.

VISUAL INPUT: "{caption}"
{f"CONTEXT: {context}" if context else ""}

ANALYSIS REQUIRED:
1. Identify any potential security concerns
2. Assess the risk level (LOW/MEDIUM/HIGH)
3. Recommend ONE specific action from: ALLOW, ALERT, LOG, ESCALATE

RESPONSE FORMAT:
Risk Level: [LOW/MEDIUM/HIGH]
Reasoning: [Brief explanation of your analysis]
Recommended Action: [ALLOW/ALERT/LOG/ESCALATE]

Your response should be concise and focused on security implications."""
    
    return base_prompt

def generate_followup_prompt(initial_response: str, low_confidence: bool = False) -> str:
    """Generate a follow-up prompt for unclear responses."""
    return f"""The previous security analysis was: "{initial_response}"

This response {'had low confidence' if low_confidence else 'was unclear'}. 
Please provide a clearer security recommendation using only these actions:
- ALLOW: Grant access/proceed
- ALERT: Raise security alert
- LOG: Record event for monitoring  
- ESCALATE: Require human review

Respond with just the action word: ALLOW, ALERT, LOG, or ESCALATE"""
