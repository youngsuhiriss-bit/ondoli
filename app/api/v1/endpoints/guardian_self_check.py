# app/api/v1/endpoints/guardian_self_check.py

from fastapi import APIRouter, HTTPException, Query
from typing import List 
from app.schemas.self_check import SelfCheckItem, SelfCheckDetail
from app.crud.user import get_senior_id_by_uid
from app.crud.self_check import get_self_checks_by_user_id, get_self_check_by_date

router = APIRouter()

@router.get("/", response_model=List[SelfCheckItem])
def get_self_check_list(uid: str):
    senior_id = get_senior_id_by_uid(uid)
    if not senior_id:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
    return get_self_checks_by_user_id(senior_id)

@router.get("/{date}", response_model=SelfCheckDetail)
def get_self_check_detail(date: str, uid: str = Query(...)):
    senior_id = get_senior_id_by_uid(uid)
    if not senior_id:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
    result = get_self_check_by_date(senior_id, date)
    if result is None:
        raise HTTPException(status_code=404, detail="해당 날짜의 진단 결과가 없습니다.")
    return result