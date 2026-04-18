# app/schemas/report.py

from typing import List
from pydantic import BaseModel
from datetime import datetime, date

class Report(BaseModel):
    user_id: str
    title: str
    summary: str
    message: str
    goal_topics: List[str]
    created_at: datetime

    sleep: str
    meal: str
    activity: str

class ReportCreateRequest(BaseModel):
    """리포트 생성 모델"""
    uid: str

class ReportSummary(BaseModel):
    date: date
    title: str

class ReportListResponse(BaseModel):
    """리포트 목록 응답 모델"""
    reports: List[ReportSummary]
    
class UserReportResponse(BaseModel):
    """리포트 응답 모델"""
    title: str
    summary: str
    message: str
    created_at: datetime