# app/crud/care_report.py

from datetime import date, timedelta
import random
import logging
from typing import List, Optional
from app.core.emotion_comments_loader import get_emotion_comment
from app.core.time import get_week_label
from app.db.firestore import get_firestore_client
from app.schemas.care_report import CareReport, EmotionSummary, LifeStatus, ScoreHistoryItem

db = get_firestore_client()
logger = logging.getLogger(__name__)

def save_care_report(report: CareReport):
    doc_ref = (
        db.collection("care_reports")
        .document(report.user_id)
        .collection("daily")
        .document(report.date)
    )
    doc_ref.set(report.dict(exclude={"user_id"}, exclude_none=True))


def get_care_report(user_id: str, date: date) -> Optional[CareReport]:
    doc_ref = (
        db.collection("care_reports")
        .document(user_id)
        .collection("daily")
        .document(date.strftime("%Y-%m-%d"))
    )

    doc = doc_ref.get()
    if not doc.exists:
        return None

    data = doc.to_dict()
    return CareReport(user_id=user_id, **data)


def get_week_start_date(today: date) -> date:
    return today - timedelta(days=today.weekday())

# 1. 마음 안정 점수
def get_mental_score(user_id: str, target_date: date) -> int:
    last_week_date = target_date - timedelta(days=7)
    start_date = get_week_start_date(last_week_date)

    doc_ref = (
        db.collection("dep_risk_result")
        .document(user_id)
        .collection("dep_risk_weekly")
        .document(start_date.strftime("%Y-%m-%d"))
    )

    doc = doc_ref.get()
    if not doc.exists:
        return -1

    data = doc.to_dict()
    return int(data.get("mental_score", -1))


# 2. 최근 4주간 마음 안정 점수
def get_mental_score_history(user_id: str, target_date: date) -> List[int]:
    results = []

    base_date = get_week_start_date(target_date) - timedelta(weeks=1)
    for i in range(4):
        week_date = base_date - timedelta(weeks=3 - i)
        doc_ref = (
            db.collection("dep_risk_result")
            .document(user_id)
            .collection("dep_risk_weekly")
            .document(week_date.strftime("%Y-%m-%d"))
        )

        doc = doc_ref.get()
        if not doc.exists:
            continue

        data = doc.to_dict()
        score = data.get("mental_score", -1)
        if score != -1:
            results.append(
                ScoreHistoryItem(
                    week=get_week_label(week_date),
                    score=int(score)
                )
            )

    return results


# 3. 최근 3일간 감정 통계
def get_emotion_summary(user_id: str, target_date: date) -> EmotionSummary:
    emotion_counts = {}

    for i in range(1, 4):
        day = target_date - timedelta(days=i)
        doc_ref = (
            db.collection("dep_risk_result")
            .document(user_id)
            .collection("emotion_analysis")
            .document(day.strftime("%Y-%m-%d"))
        )

        doc = doc_ref.get()
        if not doc.exists:
            continue

        data = doc.to_dict()
        emotion_count = data.get("emotion_count", {})

        for emotion, count in emotion_count.items():
            if emotion == "neutral":
                continue
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + count

    if not emotion_counts:
        return EmotionSummary(
            top_emotion="정보 없음",
            comment="감정 분석 데이터가 부족해요.")

    top_emotions = [k for k, v in emotion_counts.items() if v == max(emotion_counts.values())]
    top_emotion = random.choice(top_emotions)
    comment = get_emotion_comment(top_emotion) or "감정 추출 실패"

    return EmotionSummary(top_emotion=top_emotion, comment=comment)


# 4. 최근 3일간 생활 지표
def get_life_status(user_id: str, target_date: date) -> LifeStatus:
    status_map = {"good": 2, "fair": 1, "poor": 0}

    total = {"sleep": [], "meal": [], "activity": []}

    for i in range(1, 4):
        day = target_date - timedelta(days=i)
        doc_ref = (
            db.collection("reports")
            .document(user_id)
            .collection("daily")
            .document(day.strftime("%Y-%m-%d"))
        )

        doc = doc_ref.get()
        if not doc.exists:
            continue

        data = doc.to_dict()
        for key in ["sleep", "meal", "activity"]:
            val = data.get(key)
            if val in status_map:
                total[key].append(status_map[val])

    def avg_to_label(values: List[int]) -> str:
        if not values:
            return "fair"
        avg = sum(values) / len(values)
        if avg >= 1.5:
            return "good"
        elif avg >= 0.5:
            return "fair"
        else:
            return "poor"

    return LifeStatus(
        sleep=avg_to_label(total["sleep"]),
        meal=avg_to_label(total["meal"]),
        activity=avg_to_label(total["activity"])
    )