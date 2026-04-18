# app/core/openai_client.py

from openai import OpenAI
from app.core.config import settings

client = OpenAI(api_key=settings.OPENAI_API_KEY)

def get_openai_client() -> OpenAI:
    return client