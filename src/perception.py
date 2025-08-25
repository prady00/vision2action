import os
import base64
import requests
import json
import logging
from PIL import Image
from io import BytesIO
from typing import Tuple, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration from environment variables
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "120"))
VISION_MODEL = os.getenv("VISION_MODEL", "gemma3:4b")

VISION_PARAMS = {
    "temperature": float(os.getenv("VISION_TEMPERATURE", "0.1")),
    "num_predict": int(os.getenv("VISION_NUM_PREDICT", "200")),
    "top_p": float(os.getenv("VISION_TOP_P", "0.9")),
    "top_k": int(os.getenv("VISION_TOP_K", "40")),
}


def pil_image_to_base64(image: Image.Image) -> str:
    """Convert a PIL Image to base64-encoded string."""
    img = image.convert("RGB")
    buffered = BytesIO()
    img.save(buffered, format="JPEG", quality=85)  # Reduced quality for faster processing
    return base64.b64encode(buffered.getvalue()).decode("utf-8")


def check_ollama_availability() -> bool:
    """Check if Ollama service is available."""
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        return response.status_code == 200
    except Exception as e:
        logger.error(f"Ollama availability check failed: {e}")
        return False


def analyze_image_with_ollama(
    image: Image.Image, 
    prompt: str = "Describe this image in detail, focusing on any security-relevant elements like people, objects, activities, and potential threats or concerns."
) -> Tuple[str, float]:
    """
    Analyze image using Ollama with vision-capable models.
    Returns a tuple of (description, confidence).
    """
    try:
        # Convert image to base64
        base64_image = pil_image_to_base64(image)
        
        # Use the configured vision model
        model_to_use = VISION_MODEL
        logger.info(f"Using vision model: {model_to_use}")
        
        # Prepare the payload for vision models
        payload = {
            "model": model_to_use,
            "prompt": prompt,
            "images": [base64_image],
            "stream": False,
            "options": VISION_PARAMS
        }
        
        # Make the request to Ollama
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            timeout=OLLAMA_TIMEOUT
        )
        
        if response.status_code == 200:
            result = response.json()
            description = result.get("response", "").strip()
            
            if description:
                # Calculate confidence based on response quality
                confidence = calculate_vision_confidence(description, model_to_use)
                logger.info(f"Vision analysis successful: {description[:50]}...")
                return description, confidence
            else:
                return "❌ Empty response from vision model", 0.1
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
        error_msg = f"Vision analysis error: {str(e)}"
        logger.error(error_msg)
        return f"❌ {error_msg}", 0.0


def calculate_vision_confidence(description: str, model_name: str) -> float:
    """Calculate confidence score based on description quality and model capability."""
    if not description or len(description.strip()) < 10:
        return 0.1
    
    # Base confidence based on model capability
    model_confidence = {
        "llava:13b": 0.9,
        "llava:7b": 0.85,
        "llava:3.2": 0.75,
        "bakllava:7b": 0.8,
    }
    
    base_confidence = model_confidence.get(model_name, 0.7)
    
    # Adjust based on response characteristics
    length_bonus = min(0.1, len(description) / 500)  # Longer = more detailed
    
    # Check for security-relevant details
    security_indicators = [
        "person", "people", "individual", "human", "man", "woman",
        "object", "item", "equipment", "device", "tool",
        "activity", "action", "movement", "behavior",
        "entrance", "exit", "door", "window", "access",
        "vehicle", "car", "truck", "bike", "transport"
    ]
    
    detail_bonus = min(0.05, sum(1 for indicator in security_indicators 
                                if indicator.lower() in description.lower()) * 0.01)
    
    final_confidence = min(0.95, base_confidence + length_bonus + detail_bonus)
    return final_confidence


def analyze_image(
    image: Image.Image, 
    prompt: str = "Describe this image in detail, focusing on any security-relevant elements like people, objects, activities, and potential threats or concerns."
) -> Tuple[str, float]:
    """
    Analyze image using local Ollama vision models only.
    Returns a tuple of (description, confidence) where confidence=0.0 indicates a critical error.
    """
    # Validate input
    if not image:
        return "❌ CRITICAL ERROR: No image provided for analysis.", 0.0
    
    # Verify image is valid
    try:
        # Try to get image dimensions to verify it's valid
        width, height = image.size
        if width <= 0 or height <= 0:
            return "❌ CRITICAL ERROR: Invalid image dimensions.", 0.0
    except Exception as e:
        return f"❌ CRITICAL ERROR: Image validation failed - {str(e)}", 0.0
    
    # Check Ollama availability
    if not check_ollama_availability():
        return "❌ CRITICAL ERROR: Ollama service is not available. Please ensure Ollama is running with 'ollama serve'.", 0.0
    
    # Perform analysis with retry logic
    max_retries = int(os.getenv("MAX_RETRIES", "3")) if os.getenv("ENABLE_MODEL_FALLBACK", "true").lower() == "true" else 1
    last_error = None
    
    for attempt in range(max_retries):
        try:
            description, confidence = analyze_image_with_ollama(image, prompt)
            
            # If we got a valid response, return it
            if confidence > 0.0 and not description.startswith("❌"):
                return description, confidence
            
            last_error = description
            
            # If model fallback is enabled, try the next available model
            if os.getenv("ENABLE_MODEL_FALLBACK", "true").lower() == "true" and attempt < max_retries - 1:
                logger.warning(f"Attempt {attempt + 1} failed, trying fallback model...")
                continue
                
        except Exception as e:
            last_error = f"Analysis attempt {attempt + 1} failed: {str(e)}"
            logger.error(last_error)
    
    return f"❌ CRITICAL ERROR: All vision analysis attempts failed. Last error: {last_error}", 0.0


def describe_image(image_path: str, prompt: str = "Describe the image in detail."):
    """
    Describe an image from file path using local Ollama vision models.
    """
    try:
        with Image.open(image_path) as img:
            description, confidence = analyze_image(img, prompt)
            print(f"\n🧠 Caption: {description}")
            print(f"📊 Confidence: {confidence:.2f}")
            
            if confidence == 0.0:
                print("\n🔧 Troubleshooting:")
                print("1. Ensure Ollama is running: ollama serve")
                print("2. Install a vision model: ollama pull llava:7b")
                print("3. Check Ollama status: ollama list")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    # Test with a sample image
    image_path = "your_image.png"  # Replace with your image path
    if os.path.exists(image_path):
        describe_image(image_path, "What security concerns can you identify in this image?")
    else:
        print(f"Image file not found: {image_path}")
        print("Please provide a valid image path to test the vision analysis.")
