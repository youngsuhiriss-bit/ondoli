# app/crud/conversation.py

from typing import List, Optional, Dict
from app.db.firestore import get_firestore_client
from datetime import datetime, time, timedelta, date
from app.core.time import to_utc

db = get_firestore_client()

def get_dialogue_by_id(user_id: str, dialogue_id: str) -> Optional[List[Dict]]:
    doc_ref = db.collection("conversations").document(user_id).collection("daily").document(dialogue_id)
    doc = doc_ref.get()
    if not doc.exists:
        return None

    data = doc.to_dict()
    return data.get("dialogue")


def get_full_dialogue(user_id: str, dialogue_id: str) -> Optional[str]:
    dialogue = get_dialogue_by_id(user_id, dialogue_id)
    if dialogue is None:
        return None

    lines = []
    for turn in dialogue:
        if assistant := turn.get("assistant"):
            lines.append(f"assistant: {assistant}")
        if user := turn.get("user"):
            lines.append(f"user: {user}")
    return "\n".join(lines)


def get_user_utterances(user_id: str, dialogue_id: str) -> Optional[List[str]]:
    dialogue = get_dialogue_by_id(user_id, dialogue_id)
    if dialogue is None:
        return None

    return [turn["user"] for turn in dialogue if turn.get("user")]


def get_user_utterances_by_date(user_id: str, target_date: date) -> List[str]:
    doc_ref = db.collection("conversations").document(user_id).collection("daily")

    start_kst = datetime.combine(target_date, time.min)
    end_kst = datetime.combine(target_date + timedelta(days=1), time.min)

    # KST → UTC 변환
    start_dt = to_utc(start_kst)
    end_dt = to_utc(end_kst)

    query = (
        doc_ref
        .where("timestamp", ">=", start_dt)
        .where("timestamp", "<", end_dt)
        .order_by("timestamp")
    )
    docs = query.stream()

    utterances: List[str] = []
    for doc in docs:
        data = doc.to_dict()
        dialogue = data.get("dialogue", [])
        for turn in dialogue:
            if user_text := turn.get("user"):
                utterances.append(user_text)

    return utterances

def get_dialogues_by_date(user_id: str, target_date: date) -> str:
    doc_ref = db.collection("conversations").document(user_id).collection("daily")
    
    start_kst = datetime.combine(target_date, time.min)
    end_kst = datetime.combine(target_date + timedelta(days=1), time.min)

    start_dt = to_utc(start_kst)
    end_dt = to_utc(end_kst)

    query = (
        doc_ref
        .where("timestamp", ">=", start_dt)
        .where("timestamp", "<", end_dt)
        .order_by("timestamp")
    )
    docs = query.stream()

    lines = []
    for doc in docs:
        data = doc.to_dict()
        dialogue = data.get("dialogue", [])
        for turn in dialogue:
            if assistant := turn.get("assistant"):
                lines.append(f"온돌이: {assistant}")
            if user := turn.get("user"):
                lines.append(f"사용자: {user}")

    return "\n".join(lines)