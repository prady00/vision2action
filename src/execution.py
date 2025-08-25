import logging
import json
from datetime import datetime
from typing import Dict, Any, Optional
import os

logger = logging.getLogger(__name__)

# Create logs directory if it doesn't exist
LOG_DIR = "logs"
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

def log_security_event(decision: Dict[str, Any], image_caption: str = "") -> None:
    """Log security events to audit trail."""
    try:
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "action": decision.get("action", "unknown"),
            "confidence": decision.get("confidence", 0.0),
            "risk_level": decision.get("risk_level", "UNKNOWN"),
            "escalated": decision.get("escalated", False),
            "reason": decision.get("reason", ""),
            "image_caption": image_caption[:200],  # Truncate for storage
        }
        
        # Write to daily log file
        log_file = os.path.join(LOG_DIR, f"security_log_{datetime.now().strftime('%Y%m%d')}.jsonl")
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")
        
        logger.info(f"Security event logged: {decision['action']}")
    except Exception as e:
        logger.error(f"Failed to log security event: {e}")

def execute_action(decision: Dict[str, Any], image_caption: str = "") -> str:
    """
    Execute the planned action with comprehensive logging.
    
    Args:
        decision: Decision dictionary from safeguards
        image_caption: Original image caption for logging
        
    Returns:
        Human-readable result message
    """
    action = decision.get("action", "uncertain_action")
    confidence = decision.get("confidence", 0.0)
    risk_level = decision.get("risk_level", "UNKNOWN")
    escalated = decision.get("escalated", False)
    reason = decision.get("reason", "")
    
    logger.info(f"Executing action: {action} (confidence: {confidence:.2f}, risk: {risk_level})")
    
    # Log all actions for audit trail
    log_security_event(decision, image_caption)
    
    # Execute based on action type
    result_messages = {
        "allow_access": {
            "success": "✅ **Access Granted**",
            "details": f"Entry permitted based on analysis (Confidence: {confidence:.1%}, Risk: {risk_level})"
        },
        "raise_alert": {
            "success": "🚨 **Security Alert Raised**",
            "details": f"Security team notified (Risk Level: {risk_level}, Confidence: {confidence:.1%})"
        },
        "log_event": {
            "success": "📝 **Event Logged**",
            "details": f"Incident recorded for monitoring (Risk: {risk_level})"
        },
        "escalate_to_human": {
            "success": "👤 **Escalated to Human Operator**",
            "details": f"Manual review required - {reason}"
        },
        "uncertain_action": {
            "success": "❓ **Action Unclear**",
            "details": "Unable to determine appropriate action - escalating to human review"
        }
    }
    
    message_info = result_messages.get(action, result_messages["uncertain_action"])
    
    # Add escalation notice if applicable
    escalation_notice = ""
    if escalated and action != "escalate_to_human":
        escalation_notice = "\n⚠️ *Note: This decision was escalated due to safety protocols*"
    
    # Special handling for high-risk scenarios
    risk_notice = ""
    if risk_level == "HIGH":
        risk_notice = "\n🔴 **HIGH RISK SCENARIO** - Enhanced monitoring activated"
    elif risk_level == "MEDIUM":
        risk_notice = "\n🟡 **Medium Risk** - Standard monitoring in effect"
    
    final_result = f"{message_info['success']}\n\n{message_info['details']}{escalation_notice}{risk_notice}"
    
    # Additional logging for critical actions
    if action in ["raise_alert", "escalate_to_human"] or risk_level == "HIGH":
        logger.warning(f"Critical action executed: {action} - {reason}")
    
    return final_result

def get_execution_summary() -> Dict[str, Any]:
    """Get summary of recent executions for monitoring."""
    try:
        today = datetime.now().strftime('%Y%m%d')
        log_file = os.path.join(LOG_DIR, f"security_log_{today}.jsonl")
        
        if not os.path.exists(log_file):
            return {"total": 0, "actions": {}, "high_risk_count": 0}
        
        actions = {}
        high_risk_count = 0
        total = 0
        
        with open(log_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())
                    action = entry.get("action", "unknown")
                    actions[action] = actions.get(action, 0) + 1
                    
                    if entry.get("risk_level") == "HIGH":
                        high_risk_count += 1
                    
                    total += 1
                except json.JSONDecodeError:
                    continue
        
        return {
            "total": total,
            "actions": actions,
            "high_risk_count": high_risk_count,
            "date": today
        }
    except Exception as e:
        logger.error(f"Failed to get execution summary: {e}")
        return {"error": str(e)}
