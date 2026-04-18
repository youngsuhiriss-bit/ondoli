# app/api/v1/endpoints/care_report.py

from typing import List, Optional
from fastapi import APIRouter, HTTPException
from datetime import date, datetime
from app.schemas.care_report import CareReport, CareReportResponse, EmotionSummary, LifeStatus, ScoreHistoryItem
from app.crud.user import get_user_id_by_uid
from app.crud.care_report import (
    get_care_report,
    save_care_report,
    get_mental_score,
    get_mental_score_history,
    get_emotion_summary,
    get_life_status
)
from app.core.time import get_now_kst
from app.prompts.care_report import build_care_report_prompt
from app.prompts.system import SYSTEM_PROMPT
from app.core.openai_client import get_openai_client

router = APIRouter()
client = get_openai_client()

def generate_summary(
    score_history: List[ScoreHistoryItem],
    emotion_summary: EmotionSummary,
    life_status: LifeStatus,
) -> str:
    prompt = build_care_report_prompt(score_history, emotion_summary, life_status)

    response = client.chat.completions.create(
        model="gpt-4o",
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3
    )

    return response.choices[0].message.content.strip()


@router.get("/", response_model=CareReportResponse)
def create_or_get_care_report(uid: str, date: Optional[str] = None): 
    user_id = get_user_id_by_uid(uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")

    now = get_now_kst()
    target_date = datetime.strptime(date, "%Y-%m-%d").date() if date else now.date()

    # 이미 존재하면 바로 반환
    existing = get_care_report(user_id, target_date)
    if existing:
        return CareReportResponse(**existing.dict(exclude={"user_id"}))

    mental_score = get_mental_score(user_id, target_date)
    score_history = get_mental_score_history(user_id, target_date)
    emotion_summary = get_emotion_summary(user_id, target_date)
    life_status = get_life_status(user_id, target_date)

    summary = generate_summary(
        score_history=score_history,
        emotion_summary=emotion_summary,
        life_status=life_status,
    )

    report = CareReport(
        date=target_date.isoformat(),
        user_id=user_id,
        mental_score=mental_score,
        score_history=score_history,
        emotion_summary=emotion_summary,
        life_status=life_status,
        summary=summary,
    )

    save_care_report(report)
    return CareReportResponse(**report.dict(exclude={"user_id"}))