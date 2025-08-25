# 🛡️ AI Security Agent

A local AI-powered security system that analyzes images for threats using Ollama vision and reasoning models. Features a Streamlit web interface with real-time analysis, confidence scoring, and automated security decision-making.

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Install Ollama & Models
Download [Ollama](https://ollama.ai/download), then pull required models:
```bash
ollama pull gemma2:2b        # Vision analysis
ollama pull llama3.1:8b     # Security reasoning
```

### 3. Configure Environment
Create `.env` file:
```env
VISION_MODEL=gemma3:4b
REASONING_MODEL=llama3.1:8b
OLLAMA_BASE_URL=http://localhost:11434
CONFIDENCE_THRESHOLD=0.7
```

### 4. Launch Application
```bash
python main.py
```

## 📂 Project Structure

```
├── main.py                     # Application entry point - launches Streamlit app
├── README.md                   # Project documentation
├── requirements.txt            # Python dependencies
│
├── src/                       # Core application modules
│   ├── app.py                 # Streamlit web interface and main UI logic
│   ├── perception.py          # Image analysis and vision model integration
│   ├── reasoning.py           # Security threat assessment using LLMs
│   ├── action_planner.py      # Risk-based decision making and action planning
│   ├── safeguards.py          # Confidence validation and safety checks
│   ├── execution.py           # Action execution and system interactions
│   └── prompt_generator.py    # LLM prompt templates and generation
│
```

## 🔧 File Usage Guide

### Core Application Files

- **`main.py`**: Entry point that initializes and runs the Streamlit web application
- **`src/app.py`**: Contains the main Streamlit interface with file upload, image display, and analysis controls
- **`src/perception.py`**: Handles image preprocessing and integrates with Ollama vision models for visual analysis
- **`src/reasoning.py`**: Processes vision model outputs and performs security threat assessment using LLMs
- **`src/action_planner.py`**: Determines appropriate actions based on threat level and confidence scores
- **`src/safeguards.py`**: Implements safety mechanisms including confidence thresholds and human escalation triggers
- **`src/execution.py`**: Executes planned actions and handles logging of security events
- **`src/prompt_generator.py`**: Generates structured prompts for different LLM tasks (analysis, reasoning, action planning)

### Data Directories

- **`inputs/`**: Contains sample images for testing different security scenarios
- **`outputs/`**: Stores generated security reports and analysis results
- **`logs/`**: Archives daily security event logs in JSONL format for audit and analysis
- **`experiments/`**: Development workspace for testing new features and model configurations

