# app/api/v1/endpoints/self_check.py

from fastapi import APIRouter, HTTPException
from typing import List
from app.schemas.self_check import SelfCheckOverviewResponse
from app.crud.user import get_user_id_by_uid
from app.crud.self_check import get_all_self_check_records, get_latest_self_check, get_recent_self_check_records, update_feedback_in_self_check
from app.prompts.self_check import build_feedback_prompt
from app.core.openai_client import get_openai_client

router = APIRouter()
client = get_openai_client()

@router.get("/report", response_model=SelfCheckOverviewResponse)
def get_self_check_report(uid: str):
    user_id = get_user_id_by_uid(uid)
    if not user_id:
        raise HTTPException(status_code=404, detail="해당 사용자를 찾을 수 없습니다.")

    all_records = get_all_self_check_records(user_id)
    recent_records = all_records[-5:] if len(all_records) >= 5 else all_records

    doc_id, latest_record = get_latest_self_check(user_id)

    if latest_record is None:
        return SelfCheckOverviewResponse(all=[], recent=[], feedback="")
    
    if "feedback" in latest_record:
        feedback = latest_record["feedback"]
    else:
        score_list_text = "\n".join([f"{r.date}: {r.score}점" for r in recent_records])
        prompt = build_feedback_prompt(score_list_text)
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{ "role": "user", "content": prompt }],
            temperature=0.7
        )
        feedback = response.choices[0].message.content.strip()

        update_feedback_in_self_check(user_id, doc_id, feedback)

    return SelfCheckOverviewResponse(
        all=all_records,
        recent=recent_records,
        feedback=feedback
    )
