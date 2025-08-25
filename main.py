#!/usr/bin/env python3
"""
Main entry point for the Vision-Aware AI Security Agent.

This script launches the Streamlit application from the src directory.
Run with: python main.py
"""

import sys
import os
import subprocess

def main():
    """Launch the Streamlit application."""
    # Add src directory to Python path
    src_path = os.path.join(os.path.dirname(__file__), 'src')
    if src_path not in sys.path:
        sys.path.insert(0, src_path)
    
    # Get the path to the app.py file in src
    app_path = os.path.join(src_path, 'app.py')
    
    if not os.path.exists(app_path):
        print("Error: app.py not found in src directory")
        sys.exit(1)
    
    # Launch Streamlit
    try:
        subprocess.run([sys.executable, '-m', 'streamlit', 'run', app_path])
    except KeyboardInterrupt:
        print("\nApplication stopped by user")
    except Exception as e:
        print(f"Error launching application: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
