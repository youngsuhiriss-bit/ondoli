# app/schemas/dep_risk_weekly.py

from pydantic import BaseModel
from datetime import datetime
from enum import Enum

class RiskLevel(str, Enum):
    SAFE = "safe"
    WARNING = "warning"

class DepRiskWeekly(BaseModel):
    user_id: str
    start_date: datetime
    end_date: datetime
    symptom_score: float
    emotion_score: float
    mental_score: int
    mental_level: RiskLevel
    created_at: datetime