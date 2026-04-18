# app/crud/goal.py

import calendar
from typing import Dict, Optional, List
from datetime import date
from app.schemas.goal import Goal
from app.db.firestore import get_firestore_client

db = get_firestore_client()

def get_goal_templates_by_topics(topics: List[str]) -> List[Dict[str, str]]:
    goal_templates = []
    for topic in topics:
        doc_ref = db.collection("goal_templates").document(topic)
        doc = doc_ref.get()
        if doc.exists:
            data = doc.to_dict()
            goals = data.get("goals", {})
            for goal_id, goal_text in goals.items():
                goal_templates.append({
                    "topic": topic,
                    "goal_id": goal_id,
                    "goal": goal_text
                })
    return goal_templates


def get_goal_text_by_id(topic: str, goal_id: str) -> Optional[str]:
    doc_ref = db.collection("goal_templates").document(topic)
    doc = doc_ref.get()
    if doc.exists:
        goals = doc.to_dict().get("goals", {})
        return goals.get(goal_id)
    return None


def save_today_goal(goal: Goal):
    doc_ref = (
        db.collection("goals")
        .document(goal.user_id)
        .collection("daily")
        .document(goal.date)
    )
    doc_ref.set(goal.dict(exclude_none=True))


def get_goal_by_date(user_id: str, target_date: date) -> Optional[Goal]:
    doc_ref = (
        db.collection("goals")
        .document(user_id)
        .collection("daily")
        .document(target_date.strftime("%Y-%m-%d"))
    )
    doc = doc_ref.get()
    if doc.exists:
        return Goal(**doc.to_dict())
    return None


def update_goal_completion(user_id: str, target_date: date, is_completed: bool):
    doc_ref = (
        db.collection("goals")
        .document(user_id)
        .collection("daily")
        .document(target_date.strftime("%Y-%m-%d"))
    )
    doc_ref.update({"is_completed": is_completed})


def get_monthly_goals(user_id: str, year: int, month: int) -> List[Goal]:
    start_date = date(year, month, 1)
    last_day = calendar.monthrange(year, month)[1]
    end_date = date(year, month, last_day)

    query = (
        db.collection("goals")
        .document(user_id)
        .collection("daily")
        .where("date", ">=", start_date.strftime("%Y-%m-%d"))
        .where("date", "<=", end_date.strftime("%Y-%m-%d"))
    )

    docs = query.stream()
    return [Goal(**doc.to_dict()) for doc in docs]