import streamlit as st
from PIL import Image
import io
import logging
from perception import analyze_image
from prompt_generator import generate_prompt
from reasoning import run_llm_reasoning
from action_planner import plan_action
from execution import execute_action, get_execution_summary
from safeguards import check_confidence_and_fallback, validate_decision_chain


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

st.set_page_config(
    page_title="🛡️ AI Security Agent", 
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for cleaner UI
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #1e3c72 0%, #2a5298 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-container {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #007bff;
        margin: 0.5rem 0;
    }
    .step-header {
        background: #e9ecef;
        padding: 0.8rem;
        border-radius: 6px;
        margin: 1rem 0 0.5rem 0;
        border-left: 4px solid #28a745;
    }
    .risk-high { border-left-color: #dc3545 !important; }
    .risk-medium { border-left-color: #ffc107 !important; }
    .risk-low { border-left-color: #28a745 !important; }
    .analysis-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 1rem 0;
    }
    .sidebar-metric {
        background: #f8f9fa;
        padding: 0.8rem;
        border-radius: 6px;
        margin: 0.5rem 0;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# Enhanced Sidebar with better organization
with st.sidebar:
    st.markdown("""
    <div style="background: #f8f9fa; border-radius: 8px; border: 1px solid #e0e0e0; padding: 0.8rem; margin-bottom: 1rem; text-align: center;">
        <h3 style="margin:0; color:#007bff;">System Dashboard</h3>
    </div>
    """, unsafe_allow_html=True)
    
    # System Status Section
    with st.container():
        summary = get_execution_summary()
        if "error" not in summary:
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"""
                <div class="sidebar-metric">
                    <h4 style="margin:0; color:#007bff;">{summary["total"]}</h4>
                    <p style="margin:0; font-size:0.8rem;">Total Events</p>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                st.markdown(f"""
                <div class="sidebar-metric">
                    <h4 style="margin:0; color:#dc3545;">{summary["high_risk_count"]}</h4>
                    <p style="margin:0; font-size:0.8rem;">High Risk</p>
                </div>
                """, unsafe_allow_html=True)
            
            if summary["actions"]:
                st.markdown("**📊 Action Breakdown**")
                for action, count in summary["actions"].items():
                    st.markdown(f"• **{action.replace('_', ' ').title()}**: {count}")
        else:
            st.warning("⚠️ Unable to load system status")
    
    st.markdown("---")
    
    # Configuration Section
    st.markdown("### ⚙️ Configuration")
    
    confidence_threshold = st.slider(
        "🎯 Confidence Threshold", 
        min_value=0.1, 
        max_value=0.95, 
        value=0.7, 
        step=0.05,
        help="Minimum confidence required before escalation"
    )
    
    show_debug = st.toggle("🔍 Debug Mode", value=False)
    
    st.markdown("---")

# Main interface with enhanced header
st.markdown("""
<div class="main-header">
    <h1 style="margin:0; color:white">🛡️ AI Security Agent</h1>
    <p style="margin:0.5rem 0 0 0; opacity:0.9; color: white;">Intelligent Visual Security Analysis & Response System</p>
</div>
""", unsafe_allow_html=True)

# Instructions in an expandable section
with st.expander("ℹ️ How it works", expanded=False):
    st.markdown("""
    **Upload an image for comprehensive AI-powered security analysis:**
    
    🔍 **Step 1: Perception** - Advanced computer vision analyzes visual content  
    🧠 **Step 2: Reasoning** - AI determines security implications and risks  
    ⚡ **Step 3: Action Planning** - System recommends appropriate responses  
    🛡️ **Step 4: Safeguards** - Multi-layer validation ensures safety  
    📝 **Step 5: Execution** - Secure action execution with full audit logging
    """)

# File uploader with enhanced styling
st.markdown("### 📷 Upload Image for Analysis")
uploaded_file = st.file_uploader(
    label="Choose an image file",
    type=["jpg", "jpeg", "png"],
    help="Supported formats: JPG, JPEG, PNG • Max size: 200MB",
    label_visibility="collapsed"
)

# Welcome message when no file is uploaded
if uploaded_file is None:
    st.markdown("""
    <div class="analysis-card" style="text-align: center; padding: 3rem;">
        <h3 style="color: #6c757d;">👆 Upload an image to begin security analysis</h3>
        <p style="color: #6c757d;">The AI agent will analyze your image and provide detailed security insights</p>
    </div>
    """, unsafe_allow_html=True)

if uploaded_file is not None:
    try:
        image = Image.open(uploaded_file)
        
        # Image display section with better layout
        st.markdown('<div class="step-header"><h3 style="margin:0;">📸 Image Preview</h3></div>', unsafe_allow_html=True)
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.image(image, caption="Uploaded Image", width=None)
        
        with col2:
            st.markdown(f"""
            <div class="analysis-card">
                <h4>📋 Image Details</h4>
                <p><strong>Dimensions:</strong> {image.size[0]} × {image.size[1]} px</p>
                <p><strong>Color Mode:</strong> {image.mode}</p>
                <p><strong>Format:</strong> {getattr(image, 'format', 'Unknown')}</p>
                <p><strong>File Size:</strong> {len(uploaded_file.getvalue()) / 1024:.1f} KB</p>
            </div>
            """, unsafe_allow_html=True)

        # Analysis Pipeline with progress tracking
        analysis_progress = st.progress(0)
        status_text = st.empty()
        
        # Step 1: Perception
        status_text.text("🔍 Step 1/5: Analyzing visual content...")
        analysis_progress.progress(20)
        
        with st.spinner("Processing image..."):
            caption, perception_confidence = analyze_image(image)

        # Check for critical perception errors
        if perception_confidence == 0.0 or caption.startswith("❌ CRITICAL ERROR:"):
            # Clear progress and show error
            analysis_progress.empty()
            status_text.empty()
            
            st.markdown('<div class="step-header"><h3 style="margin:0;">❌ Analysis Failed</h3></div>', unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="analysis-card" style="border-left: 4px solid #dc3545;">
                <h4 style="color: #721c24;">🚨 Critical Error in Visual Analysis</h4>
                <p style="font-size: 1.1rem; line-height: 1.6; color: #721c24;">
                    <strong>{caption}</strong>
                </p>
                <div style="background: #f8d7da; border: 1px solid #f5c6cb; border-radius: 4px; padding: 1rem; margin-top: 1rem;">
                    <h5 style="margin: 0 0 0.5rem 0; color: #721c24;">🔧 Troubleshooting Steps:</h5>
                    <ul style="margin: 0; padding-left: 1.5rem; color: #721c24;">
                        <li>Check that Ollama is running: <code>ollama serve</code></li>
                        <li>Install required vision models: <code>ollama pull llava:7b</code></li>
                        <li>Verify available models: <code>ollama list</code></li>
                        <li>Try uploading a different image</li>
                        <li>Check Ollama server logs for detailed error information</li>
                    </ul>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Log the error for debugging
            logging.error(f"Critical perception error: {caption}")
            
            # Exit further processing - don't continue with the analysis pipeline
            if show_debug:
                with st.expander("🔍 Debug Information"):
                    st.code(f"Error details: {caption}")
                    st.code(f"Confidence: {perception_confidence}")
            
        else:
            # Continue with normal processing only if perception succeeded
            st.markdown('<div class="step-header"><h3 style="margin:0;">1️⃣ Visual Perception Results</h3></div>', unsafe_allow_html=True)
            
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"""
                <div class="analysis-card">
                    <h4>🔍 Scene Description</h4>
                    <p style="font-size: 1.1rem; line-height: 1.6;">{caption}</p>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                confidence_color = "#28a745" if perception_confidence > 0.7 else "#ffc107" if perception_confidence > 0.4 else "#dc3545"
                st.markdown(f"""
                <div class="metric-container">
                    <h4 style="margin:0; color:{confidence_color};">{perception_confidence:.1%}</h4>
                    <p style="margin:0;">Vision Confidence</p>
                </div>
                """, unsafe_allow_html=True)

            if show_debug:
                with st.expander("🔍 Debug: Perception Details"):
                    st.code(f"Raw perception output: {caption}")

            # Step 2: Reasoning
            status_text.text("🧠 Step 2/5: Generating security analysis...")
            analysis_progress.progress(40)
            
            with st.spinner("Generating AI prompt..."):
                prompt = generate_prompt(caption)

            if show_debug:
                with st.expander("🧠 Debug: Generated Prompt"):
                    st.code(prompt)

            status_text.text("🤖 Step 3/5: Running AI reasoning...")
            analysis_progress.progress(60)
            
            with st.spinner("AI analyzing security implications..."):
                llm_output, llm_confidence = run_llm_reasoning(prompt)

            st.markdown('<div class="step-header"><h3 style="margin:0;">2️⃣ AI Security Analysis</h3></div>', unsafe_allow_html=True)
            
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"""
                <div class="analysis-card">
                    <h4>🤖 Security Assessment</h4>
                    <p style="font-size: 1.1rem; line-height: 1.6;">{llm_output}</p>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                llm_confidence_color = "#28a745" if llm_confidence > 0.7 else "#ffc107" if llm_confidence > 0.4 else "#dc3545"
                st.markdown(f"""
                <div class="metric-container">
                    <h4 style="margin:0; color:{llm_confidence_color};">{llm_confidence:.1%}</h4>
                    <p style="margin:0;">Analysis Confidence</p>
                </div>
                """, unsafe_allow_html=True)

            # Step 3: Action Planning
            status_text.text("⚡ Step 4/5: Planning security response...")
            analysis_progress.progress(80)
            
            action, risk_level, action_confidence = plan_action(llm_output)

            st.markdown('<div class="step-header"><h3 style="margin:0;">3️⃣ Risk Assessment & Response Plan</h3></div>', unsafe_allow_html=True)
            
            col1, col2, col3 = st.columns(3)
            
            risk_colors = {"HIGH": "#dc3545", "MEDIUM": "#ffc107", "LOW": "#28a745", "UNKNOWN": "#6c757d"}
            risk_icons = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢", "UNKNOWN": "⚪"}
            
            with col1:
                st.markdown(f"""
                <div class="metric-container risk-{risk_level.lower()}">
                    <h4 style="margin:0; color:{risk_colors.get(risk_level, '#6c757d')};">
                        {risk_icons.get(risk_level, '⚪')} {risk_level}
                    </h4>
                    <p style="margin:0;">Risk Level</p>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                action_display = action.replace("_", " ").title()
                st.markdown(f"""
                <div class="metric-container">
                    <h4 style="margin:0; color:#007bff;">{action_display}</h4>
                    <p style="margin:0;">Recommended Action</p>
                </div>
                """, unsafe_allow_html=True)
            
            with col3:
                action_confidence_color = "#28a745" if action_confidence > 0.7 else "#ffc107" if action_confidence > 0.4 else "#dc3545"
                st.markdown(f"""
                <div class="metric-container">
                    <h4 style="margin:0; color:{action_confidence_color};">{action_confidence:.1%}</h4>
                    <p style="margin:0;">Action Confidence</p>
                </div>
                """, unsafe_allow_html=True)

            # Step 4: Safeguards
            status_text.text("🛡️ Step 5/5: Applying safety checks...")
            analysis_progress.progress(90)
            
            decision = check_confidence_and_fallback(
                llm_confidence, 
                action, 
                risk_level,
                action_confidence,
                confidence_threshold
            )

            validation = validate_decision_chain(
                perception_confidence,
                llm_confidence,
                action,
                risk_level
            )

            st.markdown('<div class="step-header"><h3 style="margin:0;">4️⃣ Safety Validation</h3></div>', unsafe_allow_html=True)
            
            if decision["escalated"]:
                st.markdown(f"""
                <div class="analysis-card" style="border-left: 4px solid #ffc107;">
                    <h4 style="color: #856404;">⚠️ Decision Escalated to Human Review</h4>
                    <p><strong>Reason:</strong> {decision['reason']}</p>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div class="analysis-card" style="border-left: 4px solid #28a745;">
                    <h4 style="color: #155724;">✅ All Safety Checks Passed</h4>
                    <p>System is proceeding with the recommended action.</p>
                </div>
                """, unsafe_allow_html=True)

            if not validation["valid"]:
                st.markdown("""
                <div class="analysis-card" style="border-left: 4px solid #dc3545;">
                    <h4 style="color: #721c24;">🚨 Validation Issues Detected</h4>
                """, unsafe_allow_html=True)
                for issue in validation["issues"]:
                    st.markdown(f"• {issue}")
                st.markdown("</div>", unsafe_allow_html=True)

            # Step 5: Execution
            analysis_progress.progress(100)
            status_text.text("✅ Analysis complete!")
            
            with st.spinner("Executing security action..."):
                result = execute_action(decision, caption)

            st.markdown('<div class="step-header"><h3 style="margin:0;">5️⃣ Execution Result</h3></div>', unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="analysis-card">
                <h4>📝 Action Execution Summary</h4>
                <div style="background: #f8f9fa; padding: 1rem; border-radius: 6px; font-family: monospace;">
                    {result}
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Clear progress indicators
            analysis_progress.empty()
            status_text.empty()

            # Debug Information in collapsible section
            if show_debug:
                with st.expander("🔍 Complete Debug Information"):
                    debug_info = {
                        "perception_confidence": perception_confidence,
                        "llm_confidence": llm_confidence,
                        "action_confidence": action_confidence,
                        "risk_level": risk_level,
                        "original_action": action,
                        "final_action": decision["action"],
                        "escalated": decision["escalated"],
                        "validation_issues": validation["issues"],
                        "confidence_threshold": confidence_threshold
                    }
                    st.json(debug_info)

    except Exception as e:
        st.markdown(f"""
        <div class="analysis-card" style="border-left: 4px solid #dc3545;">
            <h4 style="color: #721c24;">❌ Processing Error</h4>
            <p><strong>Error:</strong> {str(e)}</p>
            <p><em>Please try again with a different image or check the system logs.</em></p>
        </div>
        """, unsafe_allow_html=True)
        logging.error(f"Application error: {e}", exc_info=True)

# Enhanced Footer
st.markdown("---")
col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    st.markdown("""
    <div style="text-align: center; padding: 1rem;">
        <p style="margin: 0; color: #6c757d;">
            <strong>AI Security Agent</strong>
        </p>
        <p style="margin: 0.5rem 0 0 0; font-size: 0.8rem; color: #6c757d;">
            Built for DataHack Summit 2025
        </p>
    </div>
    """, unsafe_allow_html=True)
