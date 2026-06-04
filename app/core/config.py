import os
from dotenv import load_dotenv

# 加载 .env（从项目根目录）
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
load_dotenv(dotenv_path=env_path)

class Settings:
    KIMI_API_KEY = os.getenv("KIMI_API_KEY")
    KIMI_BASE_URL = os.getenv("KIMI_BASE_URL")
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

settings = Settings()