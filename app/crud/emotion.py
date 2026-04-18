# app/crud/emotion.py

from typing import List
from datetime import datetime
from app.db.firestore import get_firestore_client
from app.schemas.emotion import EmotionAnalysisResult

db = get_firestore_client()

def save_emotion_result(result: EmotionAnalysisResult):
    doc_ref = (
        db.collection("dep_risk_result")
        .document(result.user_id)
        .collection("emotion_analysis")
        .document(result.date)
    )
    doc_ref.set(result.dict(exclude_none=True))


def get_weekly_negative_scores(user_id: str, start_date: str, end_date: str) -> List[int]:
    query = (
        db.collection("dep_risk_result")
        .document(user_id)
        .collection("emotion_analysis")
        .where("date", ">=", start_date)
        .where("date", "<=", end_date)
    )

    docs = query.stream()

    negative_scores = []
    for doc in docs:
        data = doc.to_dict()
        sentiment = data.get("sentiment_score", {})
        negative = sentiment.get("negative", 0)
        negative_scores.append(negative)

    return negative_scores
