# app/crud/symptom.py

from typing import List, Dict, Optional
from app.schemas.symptom import SymptomAnalysisResult
from app.db.firestore import get_firestore_client
from datetime import date, datetime

db = get_firestore_client()

def save_dep_symptom_analysis(result: SymptomAnalysisResult):
    doc_ref = (
        db.collection("dep_risk_result")
        .document(result.user_id)
        .collection("dep_symptom_analysis")
        .document(result.date)
    )
    doc_ref.set(result.dict(exclude_none=True))


def get_symptom_analysis_result_by_date(user_id: str, target_date: date) -> Optional[Dict]:
    doc_ref = (
        db.collection("dep_risk_result")
        .document(user_id)
        .collection("dep_symptom_analysis")
        .document(target_date.strftime("%Y-%m-%d"))
    )
    doc = doc_ref.get()
    if doc.exists:
        data = doc.to_dict()
        return data.get("symptoms")
    return None


def get_weekly_symptom_scores(user_id: str, start_date: str, end_date: str) -> List[int]:
    query = (
        db.collection("dep_risk_result")
        .document(user_id)
        .collection("dep_symptom_analysis")
        .where("date", ">=", start_date)
        .where("date", "<=", end_date)
    )
    docs = query.stream()

    scores = []
    for doc in docs:
        data = doc.to_dict()
        score = data.get("score")
        if score is not None:
            scores.append(score)

    return scores