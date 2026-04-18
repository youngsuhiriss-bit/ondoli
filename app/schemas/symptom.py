# app/schemas/symptom.py

from pydantic import BaseModel
from typing import Optional, Dict
from datetime import datetime

class SymptomAnalysisRequest(BaseModel):
    """GPT 분석 요청 모델"""
    uid: str

class SymptomDetail(BaseModel):
    score: int
    reason: Optional[str] = None

class SymptomAnalysisResult(BaseModel):
    user_id: str
    date: str
    created_at: datetime
    score: int
    symptoms: Dict[str, SymptomDetail]
