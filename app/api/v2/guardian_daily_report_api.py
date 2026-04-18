from fastapi import APIRouter, HTTPException
from typing import List
from pydantic import BaseModel
from google.cloud import firestore
from datetime import datetime
from openai import OpenAI

API_KEY = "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"
client = OpenAI(api_key=API_KEY)

router = APIRouter()
db = firestore.Client()

class ReportRequest(BaseModel):
    guardian_uid: str
    date: str

class DepressionSymptom(BaseModel):
    name: str
    score: int

class EmotionDistribution(BaseModel):
    labels: List[str]
    data: List[int]
    colors: List[str]

class ReportStatus(BaseModel):
    meal: str
    sleep: str
    activity: str

class DailyLifestyleReport(BaseModel):
    report_date: str
    status: ReportStatus
    weekday: str
    emotion_distribution: EmotionDistribution
    depression_symptoms: List[DepressionSymptom]

weekday_map = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]

@router.post("/api/guardian/daily-report", response_model=DailyLifestyleReport)
def get_lifestyle_report(request: ReportRequest):
    uid = request.guardian_uid  # 이제 report_id는 보호자 uid로 받음
    date = request.date

    try:
        date_obj = datetime.strptime(date, "%Y-%m-%d")
        weekday_name = weekday_map[date_obj.weekday()]
    except ValueError:
        raise HTTPException(status_code=400, detail="날짜 형식이 잘못되었습니다. (예: 2025-07-06)")
    
    # senior_id 조회
    user_query = db.collection("users").where("uid", "==", uid).where("role", "==", "guardian").limit(1)
    user_docs = list(user_query.stream())
    if not user_docs:
        raise HTTPException(status_code=404, detail="해당 보호자(uid)의 정보가 없습니다.")
    
    senior_id = user_docs[0].to_dict().get("senior_id")
    if not senior_id:
        raise HTTPException(status_code=404, detail="연결된 노인 정보(senior_id)가 없습니다.")

    # 노인 리포트 조회
    report_ref = db.collection("reports").document(senior_id).collection("diary").document(date)
    report_doc = report_ref.get()
    if not report_doc.exists:
        raise HTTPException(status_code=404, detail="해당 날짜의 일상 리포트가 없습니다.")
    report_data = report_doc.to_dict()

    meal = report_data.get("meal")
    sleep = report_data.get("sleep")
    activity = report_data.get("activity")

    if not all([meal, sleep, activity]):
        raise HTTPException(status_code=400, detail="meal, sleep, activity 정보가 모두 필요합니다.")

    # 감정 분석
    emotion_doc = (
        db.collection("dep_risk_result")
        .document(senior_id)
        .collection("emotion_analysis")
        .document(date)
        .get()
    )
    if not emotion_doc.exists:
        raise HTTPException(status_code=404, detail="감정 분석 정보가 없습니다.")
    emotion_data = emotion_doc.to_dict()
    sentiment_score = emotion_data.get("sentiment_score", {})

    # 우울 증상 분석
    dep_doc = (
        db.collection("dep_risk_result")
        .document(senior_id)
        .collection("dep_symptom_analysis")
        .document(date)
        .get()
    )
    if not dep_doc.exists:
        raise HTTPException(status_code=404, detail="우울 증상 분석 정보가 없습니다.")
    dep_data = dep_doc.to_dict()
    symptoms_raw = dep_data.get("symptoms", {})

    status = ReportStatus(
        meal=meal, 
        sleep=sleep, 
        activity=activity
        )

    emotion_distribution = EmotionDistribution(
        labels=["부정", "중립", "긍정"],
        data=[
            sentiment_score.get("negative", 0),
            sentiment_score.get("neutral", 0),
            sentiment_score.get("positive", 0)
        ],
        colors=["#E74C3C", "#2ECC71", "#3498DB"]
    )

    symptoms = [
        DepressionSymptom(name=name, score=value.get("score", 0))
        for name, value in symptoms_raw.items()
    ]

    save_data = {
        "report_date": date,
        "weekday": weekday_name,
        "status": status.model_dump(),
        "emotion_distribution": emotion_distribution.model_dump(),
        "depression_symptoms": [s.model_dump() for s in symptoms]
    }
    db.collection("guardian_reports").document(senior_id).collection("daily").document(date).set(save_data)

    return DailyLifestyleReport(
        report_date=date,
        status=status,
        weekday=weekday_name,
        emotion_distribution=emotion_distribution,
        depression_symptoms=symptoms
    )

# @router.get("/api/guardian/daily-report")
# def get_daily_dates(report_id: str):
#     try:
#         senior_id = report_id  
#         daily_ref = db.collection("guardian_reports").document(senior_id).collection("daily")
#         docs = daily_ref.stream()

#         date_list = [doc.id for doc in docs]
#         date_list.sort(reverse=True)

#         return {"daily_reports": date_list}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/guardian/daily-report")
def get_daily_dates(guardian_uid: str):
    # senior_id 조회
    user_query = db.collection("users").where("uid", "==", guardian_uid).where("role", "==", "guardian").limit(1)
    user_docs = list(user_query.stream())
    if not user_docs:
        raise HTTPException(status_code=404, detail="해당 보호자(uid)의 정보가 없습니다.")

    senior_id = user_docs[0].to_dict().get("senior_id")
    if not senior_id:
        raise HTTPException(status_code=404, detail="연결된 노인 정보(senior_id)가 없습니다.")

    # 일일 리포트 리스트 조회
    daily_ref = db.collection("guardian_reports").document(senior_id).collection("daily")
    docs = daily_ref.stream()
    date_list = [doc.id for doc in docs]
    date_list.sort(reverse=True)

    return {"daily_reports": date_list}



# @router.get("/api/guardian/daily-report/{report_id}/{date}")
# def get_daily_report_detail(report_id: str, date: str):
#     """
#     날짜는 2025-07-04 형식
#     """
#     senior_id = report_id
#     doc_ref = db.collection("guardian_reports").document(senior_id).collection("daily").document(date)
#     doc = doc_ref.get()

#     if not doc.exists:
#         raise HTTPException(status_code=404, detail="리포트가 존재하지 않습니다.")

#     return doc.to_dict()

@router.get("/api/guardian/daily-report/{guardian_uid}/{date}")
def get_daily_report_detail(guardian_uid: str, date: str):
    # senior_id 조회
    user_query = db.collection("users").where("uid", "==", guardian_uid).where("role", "==", "guardian").limit(1)
    user_docs = list(user_query.stream())
    if not user_docs:
        raise HTTPException(status_code=404, detail="해당 보호자(uid)의 정보가 없습니다.")

    senior_id = user_docs[0].to_dict().get("senior_id")
    if not senior_id:
        raise HTTPException(status_code=404, detail="연결된 노인 정보(senior_id)가 없습니다.")

    # 리포트 상세 조회
    doc_ref = db.collection("guardian_reports").document(senior_id).collection("daily").document(date)
    doc = doc_ref.get()

    if not doc.exists:
        raise HTTPException(status_code=404, detail="리포트가 존재하지 않습니다.")

    return doc.to_dict()
