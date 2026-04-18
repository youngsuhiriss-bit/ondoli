# app/schemas/emotion.py

from pydantic import BaseModel
from typing import List
from datetime import datetime

class EmotionAnalysisRequest(BaseModel):
    """감정 분석 요청 모델"""
    uid: str 

class SentimentScore(BaseModel):
    positive: int
    neutral: int
    negative: int

class EmotionCount(BaseModel):
    happiness: int
    # surprise: int
    anger: int
    fear: int
    sadness: int
    neutral: int

class EmotionAnalysisResult(BaseModel):
    user_id: str
    date: str
    created_at: datetime
    sentiment_score: SentimentScore
    emotion_count: EmotionCount