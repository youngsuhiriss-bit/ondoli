# app/crud/dep_risk_weekly.py

from google.cloud import firestore
from app.schemas.dep_risk_weekly import DepRiskWeekly
from app.db.firestore import get_firestore_client

db = get_firestore_client()

def save_dep_risk_weekly(result: DepRiskWeekly):
    doc_id = result.start_date.strftime('%Y-%m-%d')
    doc_ref = (
        db.collection("dep_risk_result")
        .document(result.user_id)
        .collection("dep_risk_weekly")
        .document(doc_id)
    )
    doc_ref.set(result.dict(exclude_none=True))


def get_latest_risk_flag(user_id: str) -> bool:
    query = (
        db.collection("dep_risk_result")
        .document(user_id)
        .collection("dep_risk_weekly")
        .order_by("start_date", direction=firestore.Query.DESCENDING)
        .limit(1)
    )
    doc = next(query.stream(), None)
    if doc is None:
        return False
    
    data = doc.to_dict()
    level = data.get("mental_level")
    return level == "warning"