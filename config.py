import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Target website
    TARGET_URL = os.getenv("TARGET_URL", "https://anichin.cafe")
    
    # Database
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./anime_streams.db")
    
    # Proxy settings (optional)
    USE_PROXY = os.getenv("USE_PROXY", "false").lower() == "true"
    PROXY_HTTP = os.getenv("PROXY_HTTP", "")
    PROXY_HTTPS = os.getenv("PROXY_HTTPS", "")
    
    # Scraper settings
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))
    RETRY_ATTEMPTS = int(os.getenv("RETRY_ATTEMPTS", "3"))
    
    # API settings
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", "8000"))
    
    # Cron schedule (default: every 6 hours)
    CRON_SCHEDULE = os.getenv("CRON_SCHEDULE", "0 */6 * * *")
    
    @classmethod
    def get_proxies(cls):
        if cls.USE_PROXY:
            return {
                "http": cls.PROXY_HTTP,
                "https": cls.PROXY_HTTPS
            }
        return None
