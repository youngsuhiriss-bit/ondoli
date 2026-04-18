# app/api/v1/endpoints/dep_risk_weekly.py

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import Response
from app.schemas.dep_risk_weekly import DepRiskWeekly
from app.crud.dep_risk_weekly import save_dep_risk_weekly, get_latest_risk_flag
from app.crud.symptom import get_weekly_symptom_scores
from app.crud.emotion import get_weekly_negative_scores
from app.crud.user import update_risk_flag
from app.core.time import get_now_kst, to_utc
from datetime import timedelta, datetime
from statistics import mean
from typing import Dict, Optional
from google.api_core.exceptions import GoogleAPIError

router = APIRouter()

def calculate_mental_score(symptom: float, emotion: float) -> int:
    symptom_score = (5 - symptom) / 5 * 100
    emotion_score = (1 - emotion / 100) * 100
    return round(symptom_score * 0.7 + emotion_score * 0.3)

def classify_mental_level(score: int) -> str:
    if score >= 60:
        return "safe"
    else:
        return "warning"
    
@router.post("/weekly-result", status_code=status.HTTP_201_CREATED)
def create_weekly_result(user_id: str, date: Optional[str] = None): 
    # 1. 날짜 설정
    now = get_now_kst()
    target_date = datetime.strptime(date, "%Y-%m-%d").date() if date else now.date()

    start_date = target_date - timedelta(days=target_date.weekday())
    end_date = start_date + timedelta(days=6)

    start_date_str = start_date.strftime("%Y-%m-%d")
    end_date_str = end_date.strftime("%Y-%m-%d")

    # 2. 점수 수집
    symptom_scores = get_weekly_symptom_scores(user_id, start_date_str, end_date_str)
    emotion_scores = get_weekly_negative_scores(user_id, start_date_str, end_date_str)

    if not symptom_scores and not emotion_scores:
        raise HTTPException(status_code=404, detail="해당 기간 데이터가 없습니다.")

    # 3. 평균 계산
    symptom_avg = round(mean(symptom_scores), 2) if symptom_scores else 0.0
    emotion_avg = round(mean(emotion_scores), 2) if emotion_scores else 0.0

    # 4. 마음 점수 계산
    mental_score = calculate_mental_score(symptom_avg, emotion_avg)
    mental_level = classify_mental_level(mental_score)

    # 5. 결과 객체 생성
    result = DepRiskWeekly(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        symptom_score=symptom_avg,
        emotion_score=emotion_avg,
        mental_score=mental_score,
        mental_level=mental_level,
        created_at=to_utc(datetime.combine(target_date, datetime.min.time())),
    )

    # 6. 저장
    try:
        save_dep_risk_weekly(result)
    except GoogleAPIError:
            raise HTTPException(status_code=500, detail="분석 결과 저장 중 오류가 발생했습니다.")

    return {
        "message": "우울 위험도 분석 결과 저장 완료",
        "result": result.dict()
    }

@router.post("/risk-flag/update", status_code=status.HTTP_200_OK)
def update_user_risk_flag(user_id: str):
    try:
        is_risk = get_latest_risk_flag(user_id)
        update_risk_flag(user_id, is_risk)
    except GoogleAPIError:
        raise HTTPException(status_code=500, detail="Firestore 업데이트 중 오류가 발생했습니다.")

    return {
        "message": "최근 위험 여부 갱신 완료",
        "is_risk": is_risk
    }
