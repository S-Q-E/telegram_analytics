import os
from dotenv import load_dotenv
from typing import Optional

# Load environment variables
load_dotenv()

class Config:
    # Telegram API
    API_ID: int = int(os.getenv("API_ID", "0"))
    API_HASH: str = os.getenv("API_HASH", "")
    
    # OpenAI
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./telegram_analytics.db")
    
    # Proxy
    PROXY_URL: Optional[str] = os.getenv("PROXY_URL")
    
    # Bot
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    ADMIN_USER_ID: int = int(os.getenv("ADMIN_USER_ID", "0"))
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Analytics
    DEFAULT_POSTS_LIMIT: int = int(os.getenv("DEFAULT_POSTS_LIMIT", "100"))
    DEFAULT_DAYS_BACK: int = int(os.getenv("DEFAULT_DAYS_BACK", "30"))
    FLOOD_WAIT_DELAY: float = float(os.getenv("FLOOD_WAIT_DELAY", "0.5"))
    
    # Paths
    SESSIONS_DIR: str = "sessions"
    REPORTS_DIR: str = "reports"
    LOGS_DIR: str = "logs"

# Create directories if they don't exist
for directory in [Config.SESSIONS_DIR, Config.REPORTS_DIR, Config.LOGS_DIR]:
    os.makedirs(directory, exist_ok=True)
