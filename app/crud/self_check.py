# app/crud/self_check.py

from typing import List, Dict, Optional
from app.db.firestore import get_firestore_client
from google.cloud import firestore
from app.schemas.self_check import SelfCheckItem, SelfCheckDetail
from datetime import datetime

db = get_firestore_client()

def _to_item(doc) -> SelfCheckItem:
    data = doc.to_dict()
    return SelfCheckItem(
        date=data["timestamp"].strftime("%Y-%m-%d"),
        score=data["score"]
    )

def _to_detail(doc) -> SelfCheckDetail:
    data = doc.to_dict()
    return SelfCheckDetail(
        date=doc.id,
        score=data.get("score", -1),
        binary_answers=data.get("binary_answers", [])
    )

def get_recent_self_check_records(user_id: str, limit: int = 5) -> List[SelfCheckItem]:
    docs = (
        db.collection("self-check-scores")
        .document(user_id)
        .collection("records")
        .order_by("timestamp", direction=firestore.Query.DESCENDING)
        .limit(limit)
        .stream()
    )
    return list(reversed([_to_item(doc) for doc in docs]))

def get_all_self_check_records(user_id: str) -> List[SelfCheckItem]:
    docs = (
        db.collection("self-check-scores")
        .document(user_id)
        .collection("records")
        .order_by("timestamp", direction=firestore.Query.ASCENDING)
        .stream()
    )
    return [_to_item(doc) for doc in docs]

def get_latest_self_check(user_id: str):
    docs = (
        db.collection("self-check-scores")
        .document(user_id)
        .collection("records")
        .order_by("timestamp", direction=firestore.Query.DESCENDING)
        .limit(1)
        .stream()
    )
    for doc in docs:
        return doc.id, doc.to_dict()
    return None, None

def update_feedback_in_self_check(user_id: str, doc_id: str, feedback: str):
    doc_ref = (
        db.collection("self-check-scores")
        .document(user_id)
        .collection("records")
        .document(doc_id)
    )
    doc_ref.update({
        "feedback": feedback,
        "updated_at": datetime.now()
    })

def get_self_checks_by_user_id(user_id: str) -> List[SelfCheckItem]:
    docs = (
        db.collection("self-check-scores")
        .document(user_id)
        .collection("records")
        .order_by("timestamp", direction=firestore.Query.DESCENDING)
        .stream()
    )
    return [_to_item(doc) for doc in docs]

def get_self_check_by_date(user_id: str, date: str) -> Optional[SelfCheckDetail]:
    doc_ref = (
        db.collection("self-check-scores")
        .document(user_id)
        .collection("records")
        .document(date)
    )
    doc = doc_ref.get()
    if not doc.exists:
        return None
    return _to_detail(doc)