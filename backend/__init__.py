"""
Multi-Agent Customer Support System - Backend Module
"""

from dotenv import load_dotenv

# Load .env here so every entry point (python main.py, uvicorn, pytest) picks it
# up before modules read GEMINI_API_KEY / DATABASE_URL at import time.
load_dotenv()
