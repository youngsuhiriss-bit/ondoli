from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
import requests
import firebase_admin
from firebase_admin import credentials, firestore
import logging

logger = logging.getLogger("logger")
logging.basicConfig(level=logging.INFO)

router = APIRouter()

FIREBASE_API_KEY = "AIzaSyD8a-H8o_bokQD4-ACxB9Fo57pRNFlazyI"

def get_user_id_by_uid(uid: str) -> Optional[str]:
    query = db.collection("users").where("uid", "==", uid).limit(1)
    doc = next(query.stream(), None)
    return doc.id if doc else None

if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)

db = firestore.client()

class SendCodeRequest(BaseModel):
    phone: str  

class VerifyCodeRequest(BaseModel):
    sessionInfo: str
    code: str

class RegisterRequest(BaseModel):
    uid: str
    name: str
    role: str # senior인지 guardian인지 구분
    senior_phone: Optional[str] = Field(
        default=None,
        description="guardian일 때만 입력. senior일 때는 보내지 말 것"
    )

@router.post("/api/send-code")
async def send_code(data: SendCodeRequest):
    full_phone = f"+8210{data.phone}"
    logger.info(f"[send_code] 요청: phone={full_phone}")

    payload = {
        "phoneNumber": full_phone,
        "recaptchaToken": "test"  
        # 실제에서는 진짜 토큰 보내야됨
    }
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:sendVerificationCode?key={FIREBASE_API_KEY}"
    response = requests.post(url, json=payload)

    if response.status_code == 200:
        session_info = response.json().get("sessionInfo")
        logger.info(f"[send_code] 성공: sessionInfo={session_info}")
        return {"sessionInfo": session_info}
    else:
        logger.warning(f"[send_code] 실패: status_code={response.status_code}, body={response.text}")
        raise HTTPException(status_code=400, detail="인증번호 전송 실패")


@router.post("/api/verify-code")
async def verify_code(data: VerifyCodeRequest):
    logger.info(f"[verify_code] 요청: sessionInfo={data.sessionInfo[:10]}..., code={data.code}")
    try:
        url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPhoneNumber?key={FIREBASE_API_KEY}"
        payload = {
            "sessionInfo": data.sessionInfo,
            "code": data.code
        }
        response = requests.post(url, json=payload)

        if response.status_code != 200:
            logger.warning(f"[verify_code] 실패: status_code={response.status_code}, body={response.text}")
            raise HTTPException(status_code=401, detail="인증번호 검증 실패")

        result = response.json()
        uid = result.get("localId")
        phone_number = result.get("phoneNumber")
        logger.info(f"[verify_code] 성공: uid={uid}, phone={phone_number}")

        doc_id = get_user_id_by_uid(uid)

        if doc_id:
            logger.info(f"[verify_code] 기존 유저 로그인 성공: uid={uid}")
            return {"message": "로그인 성공", "uid": uid, "isNew": False}
        else:
            # 회원가입 
            db.collection("users").add({
                "uid": uid,
                "phone": phone_number,
                "name": None,
                "role": None,
                
            })
            logger.info(f"[verify_code] 신규 유저 등록됨: uid={uid}")
            return {
                "message": "역할 선택이 필요합니다.",
                "uid": uid,
                "phone": phone_number,
                "isNew": True
            }

    except Exception as e:
        import traceback
        print("예외 발생:", traceback.format_exc())
        logger.error(f"[verify_code] 예외 발생: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail="서버 내부 오류 ")


# @router.post("/api/register")
# async def register_user(data: RegisterRequest):
#     logger.info(f"[register_user] 요청: uid={data.uid}, name={data.name}, role={data.role}, senior_phone={data.senior_phone}")
#     try:
#         doc_id = get_user_id_by_uid(data.uid)

#         if not doc_id:
#             logger.warning(f"[register_user] 인증되지 않은 UID: {data.uid}")
#             raise HTTPException(status_code=404, detail="먼저 인증을 진행하세요.")

#         if data.role == "guardian":
#             if not data:
#                 raise HTTPException(status_code=400, detail="보호자는 노인 전화번호를 입력해야 합니다.")
#         elif data.role == "senior":
#             if data.senior_phone:
#                 raise HTTPException(status_code=400, detail="노인 계정에는 노인 전화번호를 입력하지 않아야 합니다.")
#         else:
#             raise HTTPException(status_code=400, detail="유효하지 않은 역할입니다. (senior 또는 guardian이어야 합니다)")

#         doc_ref = db.collection("users").document(doc_id)

#         update_data = {"name": data.name, "role": data.role}

#         if data.role == "guardian":
#             update_data["senior_phone"] = data.senior_phone
#         elif data.role == "senior":
#             update_data["is_risk"] = False
            
#         doc_ref.update(update_data)
#         logger.info(f"[register_user] 회원가입 완료: uid={data.uid}, role={data.role}")

#         return {"message": "회원가입 완료", "uid": data.uid, "role": data.role}

#     except Exception as e:
#         logger.error(f"[register_user] 예외 발생: {e}")
#         raise HTTPException(status_code=500, detail="회원가입 처리 중 오류가 발생했습니다.")


@router.post("/api/register")
async def register_user(data: RegisterRequest):
    logger.info(f"[register_user] 요청: uid={data.uid}, name={data.name}, role={data.role}, senior_phone={data.senior_phone}")
    try:
        doc_id = get_user_id_by_uid(data.uid)

        if not doc_id:
            logger.warning(f"[register_user] 인증되지 않은 UID: {data.uid}")
            raise HTTPException(status_code=404, detail="먼저 인증을 진행하세요.")

        update_data = {"name": data.name, "role": data.role}

        if data.role == "guardian":
            if not data.senior_phone:
                raise HTTPException(status_code=400, detail="보호자는 노인 전화번호를 입력해야 합니다.")

            full_senior_phone = f"+8210{data.senior_phone}"
            senior_query = db.collection("users").where("phone", "==", full_senior_phone).where("role", "==", "senior").limit(1)
            senior_doc = next(senior_query.stream(), None)

            if not senior_doc:
                raise HTTPException(status_code=404, detail="입력한 노인 전화번호로 등록된 사용자를 찾을 수 없습니다.")

            update_data["senior_id"] = senior_doc.id

        elif data.role == "senior":
            if data.senior_phone:
                raise HTTPException(status_code=400, detail="노인 계정에는 노인 전화번호를 입력하지 않아야 합니다.")
            update_data["is_risk"] = False

        else:
            raise HTTPException(status_code=400, detail="유효하지 않은 역할입니다.")

        doc_ref = db.collection("users").document(doc_id)
        doc_ref.update(update_data)

        logger.info(f"[register_user] 회원가입 완료: uid={data.uid}, role={data.role}")
        return {"message": "회원가입 완료", "uid": data.uid, "role": data.role}

    except Exception as e:
        logger.error(f"[register_user] 예외 발생: {e}")
        raise HTTPException(status_code=500, detail="회원가입 처리 중 오류가 발생했습니다.")
