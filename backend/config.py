import os
from pathlib import Path
from dotenv import load_dotenv

# Base Directory (Project Root)
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env file from project root
load_dotenv(BASE_DIR / ".env")

class Config:
    """Application configuration for NetSage AI."""
    BASE_DIR = BASE_DIR
    DATA_DIR = BASE_DIR / "data"
    CASES_CSV = DATA_DIR / "cases.csv"
    DATABASE_PATH = os.getenv("DATABASE_PATH", str(DATA_DIR / "netsage.db"))
    
    # Server settings
    HOST = os.getenv("FLASK_HOST", os.getenv("HOST", "127.0.0.1"))
    PORT = int(os.getenv("FLASK_PORT", os.getenv("PORT", 5000)))
    DEBUG = os.getenv("DEBUG", "True").lower() in ("true", "1", "t")
    
    # AI Engine settings
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    AI_PROVIDER = os.getenv("AI_PROVIDER", "GEMINI" if os.getenv("GEMINI_API_KEY") else "MOCK").upper()
    
    # Prompts Directory
    PROMPTS_DIR = BASE_DIR / "prompts"
    DIAGNOSE_PROMPT_PATH = PROMPTS_DIR / "diagnose_prompt.md"
    SYSTEM_INSTRUCTIONS_PATH = PROMPTS_DIR / "system_instructions.md"
