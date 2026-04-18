from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime
from firebase_admin import firestore
from app.crud.user import get_user_id_by_uid

router = APIRouter()

db = firestore.client()

class SubmitScore(BaseModel):
    uid: str
    totalScore: int
    answers: Dict[str, int]

@router.post("/api/self-check/save")
def save_score(data: SubmitScore, date: Optional[str] = None):
    score = data.totalScore

    # 점수에 따른 결과 
    if score <= 4:
        result = "정상"
    elif 5 <= score <= 7:
        result = "경계성 우울"
    else:
        result = "우울 위험군"

    user_id = get_user_id_by_uid(data.uid)
    if not user_id:
        raise HTTPException(status_code=404, detail="해당 사용자를 찾을 수 없습니다.")
    
    now = datetime.strptime(date, "%Y-%m-%d") if date else datetime.now()
    doc_id = now.strftime("%Y-%m-%d")

    binary_answers = list(data.answers.values())

    db.collection("self-check-scores").document(user_id).collection("records").document(doc_id).set({
        "score": score,
        "binary_answers": binary_answers,
        "result": result,
        "timestamp": now
    })

    return {
        "message": "점수가 저장되었습니다.",
        "uid": data.uid,
        "totalScore": score,
        "result": result
    }