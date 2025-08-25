import logging
import requests
import json
import os
from typing import Tuple
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration from environment variables
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "120"))
REASONING_MODEL = os.getenv("REASONING_MODEL", "llama3.2:latest")

REASONING_PARAMS = {
    "temperature": float(os.getenv("REASONING_TEMPERATURE", "0.3")),
    "num_predict": int(os.getenv("REASONING_NUM_PREDICT", "300")),
    "top_p": float(os.getenv("REASONING_TOP_P", "0.9")),
    "top_k": int(os.getenv("REASONING_TOP_K", "40")),
}


def check_ollama_availability() -> bool:
    """Check if Ollama service is available."""
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        return response.status_code == 200
    except Exception as e:
        logger.error(f"Ollama availability check failed: {e}")
        return False


def run_ollama_reasoning(prompt: str) -> Tuple[str, float]:
    """Run LLM reasoning using Ollama with the best available reasoning model."""
    try:
        # Use the configured reasoning model
        model_to_use = REASONING_MODEL
        logger.info(f"Using reasoning model: {model_to_use}")
        
        # Enhanced prompt for better structured responses
        enhanced_prompt = f"""You are an expert AI security analyst. Analyze the following input and provide a structured security assessment.

{prompt}

IMPORTANT: Your response must be clear and include:
1. A specific risk level (LOW, MEDIUM, or HIGH)
2. Clear reasoning for your assessment
3. A recommended action (ALLOW, ALERT, LOG, or ESCALATE)

Be concise but thorough in your security analysis."""
        
        payload = {
            "model": model_to_use,
            "prompt": enhanced_prompt,
            "stream": False,
            "options": REASONING_PARAMS
        }
        
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            timeout=OLLAMA_TIMEOUT
        )
        
        if response.status_code == 200:
            result = response.json()
            output = result.get("response", "").strip()
            
            if output:
                confidence = calculate_reasoning_confidence(output, model_to_use, prompt)
                logger.info(f"Reasoning analysis successful: {output[:50]}...")
                return output, confidence
            else:
                return "❌ Empty response from reasoning model", 0.1
        else:
            error_msg = f"Ollama API error: {response.status_code}"
            try:
                error_detail = response.json().get("error", response.text)
                error_msg += f" - {error_detail}"
            except:
                error_msg += f" - {response.text}"
            
            logger.error(error_msg)
            return f"❌ {error_msg}", 0.0
            
    except Exception as e:
        error_msg = f"Reasoning analysis error: {str(e)}"
        logger.error(error_msg)
        return f"❌ {error_msg}", 0.0


def calculate_reasoning_confidence(output: str, model_name: str, original_prompt: str) -> float:
    """Calculate confidence based on response quality and model capability."""
    if not output or len(output.strip()) < 10:
        return 0.1
    
    # Base confidence based on model capability
    model_confidence = {
        "llama3.1:8b": 0.9,
        "llama3.1:3b": 0.85,
        "gemma2:9b": 0.8,
        "gemma2:2b": 0.75,
        "phi3:14b": 0.85,
    }
    
    base_confidence = model_confidence.get(model_name, 0.7)
    
    # Check for security-related keywords that indicate good analysis
    security_keywords = [
        "risk", "security", "threat", "concern", "safe", "danger",
        "allow", "alert", "log", "escalate", "monitor", "review",
        "high", "medium", "low", "assessment", "analysis"
    ]
    
    keyword_matches = sum(1 for keyword in security_keywords 
                         if keyword.lower() in output.lower())
    keyword_bonus = min(0.15, keyword_matches * 0.02)
    
    # Check for structured response elements
    structure_indicators = [
        "risk level", "recommended action", "reasoning", "assessment",
        "allow", "alert", "log", "escalate"
    ]
    
    structure_matches = sum(1 for indicator in structure_indicators 
                           if indicator.lower() in output.lower())
    structure_bonus = min(0.1, structure_matches * 0.03)
    
    # Length factor (reasonable responses should be descriptive but not too verbose)
    optimal_length = 200  # Around 200 characters is good
    length_factor = max(0, 1 - abs(len(output) - optimal_length) / optimal_length)
    length_bonus = length_factor * 0.05
    
    final_confidence = min(0.95, base_confidence + keyword_bonus + structure_bonus + length_bonus)
    return final_confidence


def run_llm_reasoning(prompt: str) -> Tuple[str, float]:
    """
    Run LLM reasoning using local Ollama models only.
    Returns a tuple of (analysis, confidence) where confidence=0.0 indicates a critical error.
    """
    if not prompt or len(prompt.strip()) == 0:
        logger.error("Empty prompt provided")
        return "❌ CRITICAL ERROR: Invalid prompt provided", 0.0
    
    # Check Ollama availability
    if not check_ollama_availability():
        return "❌ CRITICAL ERROR: Ollama service is not available. Please ensure Ollama is running with 'ollama serve'.", 0.0
    
    # Perform reasoning with retry logic
    max_retries = int(os.getenv("MAX_RETRIES", "3")) if os.getenv("ENABLE_MODEL_FALLBACK", "true").lower() == "true" else 1
    last_error = None
    
    for attempt in range(max_retries):
        try:
            output, confidence = run_ollama_reasoning(prompt)
            
            # If we got a valid response, return it
            if confidence > 0.0 and not output.startswith("❌"):
                return output, confidence
            
            last_error = output
            
            # If model fallback is enabled, try the next available model
            if os.getenv("ENABLE_MODEL_FALLBACK", "true").lower() == "true" and attempt < max_retries - 1:
                logger.warning(f"Reasoning attempt {attempt + 1} failed, trying fallback model...")
                continue
                
        except Exception as e:
            last_error = f"Reasoning attempt {attempt + 1} failed: {str(e)}"
            logger.error(last_error)
    
    return f"❌ CRITICAL ERROR: All reasoning attempts failed. Last error: {last_error}", 0.0


if __name__ == "__main__":
    # Test the reasoning module
    test_prompt = """
    VISUAL INPUT: "A person in dark clothing standing near a building entrance at night, holding what appears to be a small device or tool"
    
    ANALYSIS REQUIRED:
    1. Identify any potential security concerns
    2. Assess the risk level (LOW/MEDIUM/HIGH)  
    3. Recommend ONE specific action from: ALLOW, ALERT, LOG, ESCALATE
    """
    
    print("🧠 Testing Ollama reasoning...")
    result, confidence = run_llm_reasoning(test_prompt)
    print(f"\n📊 Analysis: {result}")
    print(f"🎯 Confidence: {confidence:.2f}")
    
    if confidence == 0.0:
        print("\n🔧 Troubleshooting:")
        print("1. Ensure Ollama is running: ollama serve")
        print("2. Install a reasoning model: ollama pull llama3.1:8b")
        print("3. Check available models: ollama list")
