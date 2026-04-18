# app/api/v1/endpoints/symptom.py

from fastapi import APIRouter, HTTPException, status
from datetime import datetime
from typing import Optional
import json
import re
import logging

from app.schemas.symptom import SymptomAnalysisRequest, SymptomAnalysisResult, SymptomDetail
from app.core.openai_client import get_openai_client
from app.core.time import get_now_kst, to_utc
from app.prompts.symptom import symptom_prompt
from app.schemas.symptom import SymptomAnalysisRequest, SymptomAnalysisResult
from app.crud.user import get_user_id_by_uid
from app.crud.conversation import get_dialogues_by_date
from app.crud.symptom import save_dep_symptom_analysis

router = APIRouter()
client = get_openai_client()
logger = logging.getLogger(__name__)

# ======== 우울증상 분석 API ======== #
@router.post("/symptom", status_code=status.HTTP_201_CREATED)
def create_symptom_result(request: SymptomAnalysisRequest, date: Optional[str] = None):
    uid = request.uid
    user_id = get_user_id_by_uid(uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")

    try:
        # 1. 전체 대화문 가져오기
        now = get_now_kst()
        target_date = datetime.strptime(date, "%Y-%m-%d").date() if date else now.date()
        date_str = target_date.strftime("%Y-%m-%d")

        dialogues = get_dialogues_by_date(user_id, target_date)
        if dialogues is None:
            raise HTTPException(status_code=404, detail="대화 내용을 찾을 수 없습니다.")
        formatted_prompt = f"{symptom_prompt}{dialogues}"

        # 2. GPT 호출
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": formatted_prompt}],
            temperature=0.3
        )

        # 3. GPT 응답 파싱
        content = response.choices[0].message.content.strip()
        logger.info(f"[create_symptom_result] GPT 응답:\n{content}")

        cleaned = re.sub(r"^```(json)?|```$", "", content, flags=re.MULTILINE).strip()
        parsed = json.loads(cleaned)

        score = parsed.get("total", 0)
        symptoms = parsed.get("symptoms", {})

        symptom_objs = {
            name: SymptomDetail(**detail) for name, detail in symptoms.items()
        }

        # 4. 분석 결과 객체 생성
        result = SymptomAnalysisResult(
            user_id=user_id,
            date=date_str,
            created_at=to_utc(datetime.combine(target_date, datetime.min.time())),
            score=score,
            symptoms=symptom_objs
        )

        # 5. Firestore 저장
        save_dep_symptom_analysis(result)

        return {
            "message": "우울증상 분석 결과 저장 완료",
            "result": result.dict()
        }

    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="GPT 응답 파싱 실패")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"증상 분석 실패: {str(e)}")