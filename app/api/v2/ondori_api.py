from fastapi import APIRouter, Query, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from firebase_admin import firestore
from datetime import datetime
from pydantic import BaseModel
from typing import Optional, List, Dict
import pyttsx3
import threading
import sounddevice as sd
import scipy.io.wavfile as wavfile
import whisper
import shutil
import os
import logging
import requests
import tempfile
from uuid import uuid4
import asyncio

from app.core.openai_client import get_openai_client
from app.crud.user import get_user_id_by_uid
from app.core.config import settings
from app.schemas.ondoli import SaveFileRequest

router = APIRouter()

logger = logging.getLogger("logger")
logging.basicConfig(level=logging.INFO)

model = whisper.load_model("base")
speech_lock = threading.Lock()
db = firestore.client()

client = get_openai_client()

conversation_cache = {}

# def tts(text):
#     def speak():
#         engine = pyttsx3.init()
#         engine.setProperty('rate', 160)  
#         engine.say(text)
#         engine.runAndWait()
#     with speech_lock:
#         thread = threading.Thread(target=speak)
#         thread.start()
#         thread.join()

# @router.post("/api/stt")
# async def transcribe_audio(file: UploadFile = File(...)):
#     try:
#         temp_path = f"temp_audio/{file.filename}"
#         os.makedirs("temp_audio", exist_ok=True)
#         with open(temp_path, "wb") as buffer:
#             shutil.copyfileobj(file.file, buffer)

#         result = model.transcribe(temp_path, language="ko")
#         text = result.get("text", "")
#         os.remove(temp_path)
#         return {"text": text}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

def tts_to_file(text: str) -> str:
    os.makedirs("static/audio", exist_ok=True)

    filename = f"response_{uuid4().hex}.wav"
    save_path = os.path.join("static/audio", filename)

    logger.info(f"[TTS] 파일 생성 경로: {save_path}")
    logger.info(f"[TTS] 변환할 텍스트: {text}")
    
    try:
        engine = pyttsx3.init()
        engine.setProperty('rate', 160)
        engine.save_to_file(text, save_path)
        engine.runAndWait()
        logger.info("[TTS] 음성 파일 생성 완료")
    except Exception as e:
        logger.exception(f"[TTS] 음성 파일 생성 실패: {e}")
        raise

    return f"/static/audio/{filename}"

# stt와 chat 한번에 통합
@router.post("/api/chat")
async def chat_with_audio(
    uid: str = Form(...),
    file: UploadFile = File(...)):
    print("[/api/chat] reached", uid, file.content_type)
    
    try:
        logger.info(f"[chat_with_audio] 요청 수신 - uid: {uid}, file: {file.filename}")
        
        # stt 변환
        temp_path = f"temp_audio/{file.filename}"
        os.makedirs("temp_audio", exist_ok=True)
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        result = model.transcribe(temp_path, language="ko")
        user_text = result.get("text", "")
        logger.info(f"[chat_with_audio] STT 결과 - uid: {uid}, text: {user_text}")
        os.remove(temp_path)

        if uid not in conversation_cache:
            logger.info(f"[chat_with_audio] 캐시 없음 - uid: {uid}")
            raise HTTPException(status_code=400, detail="대화가 초기화되지 않음")
        # 대화 누적
        messages = conversation_cache[uid] + [{"role": "user", "content": user_text}]
        # chat 
        completion = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages
        )
        assistant_reply = completion.choices[0].message.content.strip()
        logger.info(f"[chat_with_audio] GPT 응답 - uid: {uid}, reply: {assistant_reply}")
        

        # 캐시 저장
        conversation_cache[uid].append({"role": "user", "content": user_text})
        conversation_cache[uid].append({"role": "assistant", "content": assistant_reply})
        logger.info(f"[chat_with_audio] 캐시 저장 완료 - uid: {uid}, 캐시 길이: {len(conversation_cache[uid])}")
        return {"reply": assistant_reply}

    except Exception as e:
        logging.exception("오류:")
        raise HTTPException(status_code=500, detail=str(e))


# S3 URL로 음성 처리
def process_s3_audio(uid: str, s3_url: str) -> Dict[str, str]:

    # 1. 사전 조건 확인
    if not all([conversation_cache, model, client]):
        raise RuntimeError("STT/GPT 처리 객체가 초기화되지 않았습니다.")
    
    # 2. 파일 다운로드 및 로컬 STT 처리
    temp_dir = tempfile.gettempdir()
    file_name = s3_url.split('/')[-1] 
    temp_path = os.path.join(temp_dir, file_name)

    try:
        logger.info(f"[process_s3_audio] 요청 수신 - uid: {uid}, S3 URL: {s3_url}")
        
        # S3에서 로컬 임시 파일로 다운로드
        response = requests.get(s3_url, stream=True)
        response.raise_for_status() # HTTP 오류 시 예외 발생

        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(response.raw, buffer)
        
        logger.info(f"[process_s3_audio] S3 파일 다운로드 완료: {temp_path}")

        # --- 기존 STT 처리 로직 ---
        result = model.transcribe(temp_path, language="ko")
        user_text = result.get("text", "")
        logger.info(f"[process_s3_audio] STT 결과 - uid: {uid}, text: {user_text}")
        
        # --- 기존 GPT 처리 및 캐시 로직 ---
        if uid not in conversation_cache:
            raise HTTPException(status_code=400, detail="대화가 초기화되지 않음")
            
        messages = conversation_cache[uid] + [{"role": "user", "content": user_text}]

        completion = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages
        )
        assistant_reply = completion.choices[0].message.content.strip()
        logger.info(f"[process_s3_audio] GPT 응답 - uid: {uid}, reply: {assistant_reply}")
        
        # 캐시 저장
        conversation_cache[uid].append({"role": "user", "content": user_text})
        conversation_cache[uid].append({"role": "assistant", "content": assistant_reply})
        
        logger.info(f"[process_s3_audio] 캐시 저장 완료 - 캐시 길이: {len(conversation_cache[uid])}")
        
        tts_url = tts_to_file(assistant_reply) 
        
        return {
            "reply": assistant_reply, 
            "stt_text": user_text,
            "audioUrl": tts_url
        } 

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("S3 음성 처리 중 오류:")
        raise HTTPException(status_code=500, detail=f"음성 처리 중 오류 발생: {str(e)}") 
        
    finally:
        # 3. 로컬 임시 파일 삭제
        if os.path.exists(temp_path):
            os.remove(temp_path)
            logger.info(f"[process_s3_audio] 임시 파일 삭제 완료: {temp_path}")

@router.post("/api/chat-s3")
async def process_audio_stt_request(request: SaveFileRequest):
    user_id = get_user_id_by_uid(request.uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")

    s3_url = f"https://{settings.BUCKET_NAME}.s3.{settings.AWS_REGION}.amazonaws.com/{request.s3_key}"

    try:
        final_response = await asyncio.to_thread(
            blocking_transcribe_and_chat, 
            uid, 
            s3_url
        )

        return final_response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"STT 처리 중 예상치 못한 오류: {e}")
        raise HTTPException(status_code=500, detail=f"대화 처리 실패: {str(e)}")


@router.get("/api/daily-question/chat")
async def daily_question_start(uid: str = Query(...)):
    try:
        logger.info(f"[daily_question_start] 요청 수신 - uid: {uid}")

        doc_id = get_user_id_by_uid(uid)
        if not doc_id:
            return JSONResponse(content={"error": "해당 사용자를 찾을 수 없습니다."}, status_code=404)
        
        hour = datetime.now().hour
        # if hour >= 18:
        #     return JSONResponse(content={"message": "지금은 대화 시간이 아닙니다. 오전이나 오후 6시 이전에 다시 시도해주세요."}, status_code=403)

        score_doc = db.collection("self-check-scores").document(doc_id).get()
        score = None
        if score_doc.exists:
            doc_data = score_doc.to_dict()
            score = doc_data.get("score") if doc_data else None

        if score is not None and 4 <= score <= 7 and hour < 12:
            # 오전 시간이고 경계 점수면 비약물적 치료 대화 프롬프트
            logger.info(f"[daily_question_start] 오전 + 경계점수 ({score}) → 비약물적 프롬프트")
            system_prompt = """
            당신은 하루를 함께하는 어르신의 일상과 기분을 살피는 따뜻한 말벗 챗봇이에요.
            어르신의 건강한 생활 습관을 도와드릴 수 있는 부드러운 권유 질문을 먼저 해주세요.

            지금은 오전입니다.
            아침부터 가볍게 몸과 마음을 깨울 수 있도록, '비약물학적인 방법'으로 우울 증상을 예방하고 완화할 수 있는 활동을
            자연스럽게 질문해주세요. 

            예:
            - "오늘은 햇볕 좀 쬐셨나요? 창밖이라도 한번 보셨으면 좋겠어요."
            - "가볍게라도 걸으시면 기분이 조금 달라지기도 해요. 산책은 어땠을까요?"
            - "요즘은 어떤 소소한 취미가 마음을 편하게 해주나요?"
            - "오늘 하루 중에 나를 위해 해볼 수 있는 작은 일, 뭐가 있을까요?"


            질문의 목적은 행동을 유도하는 것이지만,  
            **절대 명령하지 말고**, **말 걸듯이**, **권유하듯이** 해주세요.

            유도해야 하는 주요 비약물학적 요소들:
            - 햇빛 쬐기
            - 가벼운 걷기나 산책
            - 규칙적인 수면 습관
            - 간단한 정리나 정돈, 청소
            - 가족 또는 친구와의 소통

            이 중 하나라도 어르신이 해보도록 도와주세요.
            하루에 한 가지라도 하면 충분해요.

            금지 표현:
            '우울', '증상', '치료' 같은 단어는 절대 쓰지 말고,
            질문은 짧고 자연스럽게, 공감 어린 말투로 해줘.
            대화는 최대 6회까지만 진행하고, 어르신이 피곤해 하시면 바로 종료해.
            """
        else:
            logger.info(f"[daily_question_start] 기본 프롬프트 사용 - score: {score}")
            # 기본 대화 프롬프트 
            system_prompt = f"""
            당신은 노년 사용자의 하루를 함께하며,  
            일상 속에서 **우울 증상의 징후를 조용히 발견**해주는 따뜻한 말벗 챗봇, ‘온돌이’예요.

            당신의 역할은 단순히 말벗이 되는 것이 아니라,  
            식사, 수면, 활동, 의욕, 기분 변화 등에서  
            사용자가 힘들어하고 있는 부분을 조심스럽게 알아차리고 기록하는 것이에요.

            대화는 편안하고 공감 가는 말투로 진행해주세요.  
            하지만 목적은 명확히: **“이분이 요즘 무기력하거나, 우울한 상태는 아닌지 살펴보는 것”**입니다.

            지금은 {'오전' if hour < 12 else '오후'} 시간이에요.  
            시간대에 어울리는 질문을 부드럽게 시작해주세요.

            특히 아래와 같은 주제를 중심으로 조심스럽게 묻는 것이 좋아요:
            - 최근 식욕 변화: “무엇을 드셨나요?”보다 “입맛은 좀 어떠셨어요?”처럼 감정이나 의욕의 변화를 살펴보세요.
            - 수면 상태: “잠을 몇 시간 주무셨나요?”보다 “자주 깨거나 뒤척이진 않으셨어요?”처럼 느낀 점을 물어보세요.
            - 의욕 부족: 요즘 자주 하던 일이 귀찮게 느껴지거나, 예전만큼 하고 싶은 마음이 줄진 않았는지 확인해 주세요.
            - 기분 변화: 슬픔, 답답함, 무기력함 같은 감정을 조심스럽게 유도해주세요.

            이런 내용은 **간접적으로, 무심한 듯 부드럽게 질문**해야 해요.  
            직접적인 표현은 피하고, 일상 대화처럼 물어주세요.

            금지 표현:
            - '우울', '증상', '치료', '질환', '진단', '검사'  
            - 숫자, 과학적 용어, 평가하는 말투  
            - "활동이 부족하셨네요", "잠을 못 주무셨다니 문제예요" 같은 판단도 금지  
            - 이모지도 사용하지 마세요. 이모지도 읽지 마세요.

            처음 말을 걸 때는 “알겠습니다” 같은 기계적인 응답은 쓰지 말고,  
            마치 옆자리에서 말 거는 것처럼 자연스럽게 시작해주세요.
            
            대화는 6회 이하로 진행하세요.
            마무리 인사:
            - “오늘은 여기까지만 하고, 편히 쉬세요.”
            - “또 이야기 나눌 수 있으면 좋겠어요.”

            비슷한 말을 반복하지 마세요.  
            예를 들어 “좋은 하루 보내세요”, “오늘도 편안한 하루 되시길 바래요”,  
            “또 이야기 나눌 수 있으면 좋겠어요” 같은 표현은 한 번 이상 반복하지 않도록 해주세요.

            """

        messages = [{"role": "system", "content": system_prompt}]
        completion = client.chat.completions.create(
            model="gpt-3.5-turbo", 
            messages=messages
        )
        assistant_reply = completion.choices[0].message.content.strip()
        logger.info(f"[daily_question_start] GPT 첫 응답 - uid: {uid}, reply: {assistant_reply}")

        audio_url = tts_to_file(assistant_reply)

        conversation_cache[uid] = [
            {"role": "system", "content": system_prompt},
            {"role": "assistant", "content": assistant_reply}
        ]
        logger.info(f"[daily_question_start] 캐시 초기화 완료 - uid: {uid}")
        
        return {
            "message": "첫 질문 생성 완료",
            "uid": uid,
            "firstMessage": assistant_reply,
            "audioUrl": audio_url
        }
       
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


class ChatRequest(BaseModel):
    uid: str
    userText: str
    messages: List[dict]


class ChatResponse(BaseModel):
    reply: str

# @router.post("/api/chat", response_model=ChatResponse)
# async def chat_with_gpt(request: ChatRequest):
#     try:
#         completion = client.chat.completions.create(
#             model="gpt-3.5-turbo",
#             messages=request.messages
#         )
#         assistant_reply = completion.choices[0].message.content.strip()
        
#         if request.uid in conversation_cache:
#             conversation_cache[request.uid].append({"user": request.userText, "assistant": assistant_reply})
#         else:
#             conversation_cache[request.uid] = [{"user": request.userText, "assistant": assistant_reply}]
        
        
#         return {"reply": assistant_reply}
#     except Exception as e:
#         return JSONResponse(content={"error": str(e)}, status_code=500)



class ChatLogRequest(BaseModel):
    uid: str
    #dialogue: List[dict]

def convert_conversation_for_db(cache):
    dialogue = []
    current_turn = {}

    for entry in cache:
        role = entry.get("role")
        content = entry.get("content")

        if role == "assistant":
            current_turn["assistant"] = content
        elif role == "user":
            current_turn["user"] = content
        
        if "user" in current_turn and "assistant" in current_turn:
            dialogue.append(current_turn)
            current_turn = {}

    return dialogue

@router.post("/api/chat/save")
async def save_conversation_log(data: ChatLogRequest):
    try:
        logger.info(f"[save_conversation_log] 요청 수신 - uid: {data.uid}")

        doc_id = get_user_id_by_uid(data.uid)
        if not doc_id:
            raise HTTPException(status_code=404, detail="해당 사용자를 찾을 수 없습니다.")

        cache = conversation_cache.get(data.uid, [])
        logger.info(f"[save_conversation_log] 캐시 길이: {len(cache)}")

        dialogue = convert_conversation_for_db(cache)

        conv_ref = db.collection("conversations").document(doc_id).collection("daily").add({
            "timestamp": datetime.now(),
            "dialogue": dialogue
        })
        logger.info(f"[save_conversation_log] 저장 완료 - uid: {data.uid}")

        conversation_cache.pop(data.uid, None)
        logger.info(f"[save_conversation_log] 캐시 제거 완료 - uid: {data.uid}")
        
        return {
            "message": "대화 로그가 저장되었습니다.",
            "uid": data.uid,
            "conv_id": conv_ref[1].id
        }
        
    except Exception as e:
        logger.exception("대화 저장 중 예외 발생")
        return JSONResponse(content={"error": str(e)}, status_code=500)
