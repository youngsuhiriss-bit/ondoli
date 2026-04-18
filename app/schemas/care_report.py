# app/schemas/care_report.py

from pydantic import BaseModel
from datetime import date
from typing import List, Literal

class ScoreHistoryItem(BaseModel):
    week: str
    score: int

class EmotionSummary(BaseModel):
    top_emotion: str
    comment: str

class LifeStatus(BaseModel):
    sleep: Literal["good", "fair", "poor"]
    meal: Literal["good", "fair", "poor"]
    activity: Literal["good", "fair", "poor"]

class CareReport(BaseModel):
    date: str
    user_id: str
    mental_score: int
    score_history: List[ScoreHistoryItem]
    emotion_summary: EmotionSummary
    life_status: LifeStatus
    summary: str

class CareReportResponse(BaseModel):
    date: str  # 리포트 생성 날짜
    mental_score: int  # 마음 안정 점수 (0~100)
    score_history: List[ScoreHistoryItem]  # 최근 4주 마음 안정 점수
    emotion_summary: EmotionSummary  # 최근 3일 기준 감정 분석
    life_status: LifeStatus  # 최근 3일 기준 생활 지표 평균
    summary: str  # GPT가 생성한 자연어 리포트