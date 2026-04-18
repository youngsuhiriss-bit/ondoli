# app/api/v1/endpoints/emotion.py

from fastapi import APIRouter, HTTPException, status
from datetime import datetime
from typing import List, Optional
import requests

from app.core.time import get_now_kst, to_utc
from app.schemas.emotion import EmotionAnalysisRequest, EmotionAnalysisResult, SentimentScore, EmotionCount
from app.crud.user import get_user_id_by_uid
from app.crud.conversation import get_user_utterances_by_date
from app.crud.emotion import save_emotion_result

router = APIRouter()

def call_model_server(sentences: List[str]):
    url = "https://5af421bfe868.ngrok-free.app/predict_batch"
    payload = {"sentences": sentences}
    
    try:
        response = requests.post(url, json=payload, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectTimeout:
        raise Exception("모델 서버 연결 시간 초과")
    except requests.exceptions.ConnectionError:
        raise Exception("모델 서버에 연결할 수 없습니다.")
    except requests.exceptions.HTTPError as e:
        raise Exception(f"모델 서버 HTTP 오류: {e.response.status_code}")
    except requests.exceptions.RequestException as e:
        raise Exception(f"모델 서버 요청 예외: {str(e)}")

# ======== 감정 분석 API ======== #
@router.post("/emotion", status_code=status.HTTP_201_CREATED)
def create_emotion_result(request: EmotionAnalysisRequest, date: Optional[str] = None):
    uid = request.uid
    user_id = get_user_id_by_uid(uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")

    try:
        # 1. 사용자 발화문 가져오기
        now = get_now_kst()
        target_date = datetime.strptime(date, "%Y-%m-%d").date() if date else now.date()
        date_str = target_date.strftime("%Y-%m-%d")

        user_utterances = get_user_utterances_by_date(user_id, target_date)
        if user_utterances is None or len(user_utterances) == 0:
            raise HTTPException(status_code=404, detail="사용자 발화문이 존재하지 않습니다.")

        # 2. 모델 서버 호출
        model_response = call_model_server(user_utterances)

        score = model_response["sentiment"]["negative"]
        sentiment_score = model_response["sentiment"]
        emotion_count = model_response["emotion"]
        score = sentiment_score["negative"]

        # 3. 분석 결과 객체 생성
        result = EmotionAnalysisResult(
            user_id=user_id,
            date=date_str,
            created_at=to_utc(datetime.combine(target_date, datetime.min.time())),
            score=score,
            sentiment_score=SentimentScore(**sentiment_score),
            emotion_count=EmotionCount(**emotion_count)
        )
        
        # 4. Firestore 저장
        save_emotion_result(result)

        return {
            "message": "감정 분석 결과 저장 완료",
            "result": {
                **result.dict(),
                "result": model_response.get("result", [])
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"감정 분석 실패: {str(e)}")