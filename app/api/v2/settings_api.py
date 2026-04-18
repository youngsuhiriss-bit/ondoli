from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import firebase_admin
from firebase_admin import credentials, auth
import requests

router = APIRouter()

class ContrastRequest(BaseModel):
    contrast: bool

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
import firebase_admin
from firebase_admin import credentials, firestore

router = APIRouter()

FIREBASE_API_KEY = "AIzaSyD8a-H8o_bokQD4-ACxB9Fo57pRNFlazyI"

if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)
db = firestore.client()

class ContrastRequest(BaseModel):
    uid: str
    contrast: bool

class EditUserRequest(BaseModel):
    uid: str
    name: str
    phone: str

class DeleteRequest(BaseModel):
    sessionInfo: str
    code: str

@router.post("/api/contrast")
async def set_contrast(data: ContrastRequest):
    try:
        doc_ref = db.collection("users").document(data.uid)
        doc_ref.set({"contrast": data.contrast}, merge=True)
        return {"message": "고대비 모드 저장됨", "contrast": data.contrast}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/contrast")
async def get_contrast(uid: str = Query(...)):
    try:
        doc_ref = db.collection("users").document(uid)
        doc = doc_ref.get()
        if doc.exists:
            return {"contrast": doc.to_dict().get("contrast", False)}
        else:
            return {"contrast": False}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/manual")
async def manual():
    return {"message": "매뉴얼 페이지"}


@router.get("/api/user-info")
async def get_user_info(uid: str):
    try:
        doc = db.collection("users").document(uid).get()
        if doc.exists:
            data = doc.to_dict()
            return {"name": data.get("name"), "phone": data.get("phone")}
        else:
            raise HTTPException(status_code=404, detail="사용자 정보 없음")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/api/user-info/edit")
async def edit_user_info(data: EditUserRequest):
    try:
        full_phone = f"+8210{data.phone}"
        db.collection("users").document(data.uid).update({
            "name": data.name,
            "phone": full_phone
        })
        return {"message": "회원정보 수정 완료"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/api/user-delete")
async def delete_user(data: DeleteRequest):
    try:
        url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPhoneNumber?key={FIREBASE_API_KEY}"
        payload = {
            "sessionInfo": data.sessionInfo,
            "code": data.code
        }
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            result = response.json()
            uid = result.get("localId")
            
            doc = db.collection("users").document(uid).get()
            if not doc.exists:
                raise HTTPException(status_code=403, detail="기존 사용자 아님. 탈퇴 불가")

            auth.delete_user(uid)
            db.collection("users").document(uid).delete()
            return {"message": "회원탈퇴 완료"}
        else:
            raise HTTPException(status_code=401, detail="인증번호 검증 실패")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    

@router.get("/api/menual/youtube")
async def get_manual():
    return {
        "title": " 핸드폰 사용 매뉴얼",
        "description": "영상으로 핸드폰 사용 방법을 확인하세요.",
        "youtubeUrl": "https://www.youtube.com/watch?v=so5xvuXmyd8"
    }