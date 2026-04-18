# app/crud/user.py

from typing import Optional
from app.db.firestore import get_firestore_client

db = get_firestore_client()

def get_user_id_by_uid(uid: str) -> Optional[str]:
    query = db.collection("users").where("uid", "==", uid).limit(1)
    doc = next(query.stream(), None)
    return doc.id if doc else None

def update_risk_flag(user_id: str, is_risk: bool):
    db.collection("users").document(user_id).update({
        "is_risk": is_risk
    })

def get_risk_count(user_id: str) -> Optional[int]:
    doc = db.collection("users").document(user_id).get()
    if not doc.exists:
        return None
    data = doc.to_dict()
    return data.get("risk_count", -1)

def get_senior_id_by_uid(uid: str) -> Optional[str]:
    query = db.collection("users").where("uid", "==", uid).limit(1)
    doc = next(query.stream(), None)
    if not doc:
        return None
    data = doc.to_dict()
    return data.get("senior_id")