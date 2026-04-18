# app/core/config.py

import os
from dotenv import load_dotenv

load_dotenv()  # .env 파일 자동 로드

class Settings:
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    GOOGLE_APPLICATION_CREDENTIALS: str = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")
    SLACK_WEB_URL: str = os.getenv("SLACK_WEB_URL", "")

settings = Settings()