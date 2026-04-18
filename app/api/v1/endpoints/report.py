# app/api/v1/endpoints/report.py

from fastapi import APIRouter, HTTPException, status
from datetime import datetime
import json
import re
from typing import List, Optional
import logging

from app.core.openai_client import get_openai_client
from app.core.time import get_now_kst, to_kst
from app.schemas.report import Report, ReportCreateRequest, ReportListResponse, UserReportResponse
from app.crud.user import get_user_id_by_uid
from app.crud.conversation import get_dialogues_by_date
from app.crud.report import save_report, get_reports_by_user_id, get_report_by_date
from app.crud.symptom import get_symptom_analysis_result_by_date
from app.prompts.report import report_prompt
from app.prompts.system import SYSTEM_PROMPT

router = APIRouter()
client = get_openai_client()
logger = logging.getLogger(__name__)


def get_detected_topics(symptoms: dict) -> List[str]:
    return [k for k, v in symptoms.items() if v.get("score", 0) > 0]


# ========== 리포트 생성 API ========== #
@router.post("/", status_code=status.HTTP_201_CREATED)
def create_report(request: ReportCreateRequest, date: Optional[str] = None):
    uid = request.uid
    user_id = get_user_id_by_uid(uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")

    # 1. 오늘 날짜 대화문 가져오기
    now = get_now_kst()
    # now = datetime(2025, 6, 8, 19, 0, 0)

    target_date = datetime.strptime(date, "%Y-%m-%d").date() if date else now.date()
    date_str = target_date.strftime("%Y-%m-%d")

    logger.info(f"[create_report] date_str = {date_str}")

    dialogues = get_dialogues_by_date(user_id, target_date)
    if not dialogues:
        raise HTTPException(status_code=404, detail="해당 날짜의 대화가 존재하지 않습니다.")

    formatted_prompt = f"{report_prompt}{dialogues}"
    # logger.info(f"[create_report] 대화 기록:\n{dialogues}")

    try:
        # 2. GPT 호출
        response = client.chat.completions.create(
            model="gpt-4o",
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": formatted_prompt},
            ],
            temperature=0.3
        )

        # 3. GPT 응답 파싱
        content = response.choices[0].message.content.strip()
        logger.info(f"[create_report] GPT 응답:\n{content}")

        cleaned = re.sub(r"^```(json)?|```$", "", content, flags=re.MULTILINE).strip()
        parsed = json.loads(cleaned)

        # 4. 목표 주제 설정
        symptoms = get_symptom_analysis_result_by_date(user_id, target_date)
        goal_topics = get_detected_topics(symptoms) if symptoms else []

        # 5. 리포트 객체 생성
        report = Report(
            user_id = user_id,
            title = parsed["title"],
            summary = parsed["summary"],
            message = parsed["message"],
            sleep = parsed["sleep"],
            meal = parsed["meal"],
            activity = parsed["activity"],
            goal_topics = goal_topics,
            created_at = date_str
        )
        
        # 6. Firestore 저장
        save_report(report)

        return {
            "message": "리포트 저장 완료",
            "result": report.dict()
        }

    except json.JSONDecodeError:
            raise HTTPException(status_code=500, detail="GPT 응답 파싱 실패")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"리포트 저장 실패: {str(e)}")


# ========== 리포트 목록 조회 API ========== #
@router.get("/", response_model=ReportListResponse)
async def get_report_list(uid: str):
    user_id = get_user_id_by_uid(uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")
    reports = get_reports_by_user_id(user_id)
    return ReportListResponse(reports=reports)


# ========== 리포트 상세 조회 API ========== #
@router.get("/by-date", response_model=UserReportResponse)
def get_report(uid: str, date: str):
    logger.info(f"[get_report] 요청 uid = {uid}, date = {date}")

    user_id = get_user_id_by_uid(uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")

    report = get_report_by_date(user_id, date)
    if not report:
        raise HTTPException(status_code=404, detail="리포트를 찾을 수 없습니다.")

    logger.info(f"[get_report] 조회된 리포트 created_at (UTC): {report.created_at}")
    report.created_at = to_kst(report.created_at)
    logger.info(f"[get_report] created_at (KST 변환 후): {report.created_at}")
    return UserReportResponse(**report.dict())