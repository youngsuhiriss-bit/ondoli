# app/api/v1/endpoints/goal.py

import calendar
import random
import logging
from typing import Dict, List, Optional
from fastapi import APIRouter, HTTPException, status, Query
from datetime import date, datetime, timedelta
from app.schemas.goal import GoalCreateRequest, GoalResponse, Goal, GoalSummaryResponse
from app.crud.goal import save_today_goal, get_goal_by_date, update_goal_completion, get_monthly_goals, get_goal_templates_by_topics, get_goal_text_by_id
from app.crud.user import get_user_id_by_uid
from app.crud.report import get_report_by_date
from app.core.time import get_now_kst, to_utc

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/recommended", status_code=status.HTTP_200_OK)
def get_recommended_goals(uid: str, date: Optional[str] = None):
    user_id = get_user_id_by_uid(uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")

    now = get_now_kst()
    target_date = datetime.strptime(date, "%Y-%m-%d").date() if date else now.date()

    report = get_report_by_date(user_id, target_date.strftime("%Y-%m-%d"))
    if not report:
        raise HTTPException(status_code=404, detail="해당 날짜의 리포트가 없습니다.")

    topics = report.goal_topics

    if not topics:
        topics = ["건강습관"]
    elif len(topics) == 1:
        topics.append("건강습관")
    
    if len(topics) > 2:
        topics = random.sample(topics, 2)

    goal_templates = get_goal_templates_by_topics(topics)
    return goal_templates


@router.post("/today", status_code=status.HTTP_201_CREATED)
def create_today_goal(request: GoalCreateRequest, date: Optional[str] = None):
    user_id = get_user_id_by_uid(request.uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")

    now = get_now_kst()
    target_date = datetime.strptime(date, "%Y-%m-%d").date() if date else (now + timedelta(days=1)).date()
    date_str = target_date.strftime("%Y-%m-%d")

    if get_goal_by_date(user_id, target_date):
        raise HTTPException(status_code=400, detail="이미 오늘의 목표가 존재합니다.")

    goal_text = get_goal_text_by_id(request.topic, request.goal_id)
    if goal_text is None:
        raise HTTPException(status_code=404, detail="해당 목표 ID를 찾을 수 없습니다.")

    goal = Goal(
        user_id=user_id,
        date=date_str,
        topic=request.topic,
        goal_id=request.goal_id,
        goal=goal_text,
        is_completed=False,
        created_at=to_utc(datetime.combine(target_date, datetime.min.time()))
    )
    save_today_goal(goal)
    return {"message": "오늘의 목표가 저장되었습니다."}


@router.get("/today", response_model=GoalResponse)
def get_today_goal(uid: str, date: Optional[str] = None):
    user_id = get_user_id_by_uid(uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")

    now = get_now_kst()
    target_date = datetime.strptime(date, "%Y-%m-%d").date() if date else now.date()

    goal = get_goal_by_date(user_id, target_date)

    if not goal:
        raise HTTPException(status_code=404, detail="오늘의 목표가 존재하지 않습니다.")

    return goal


@router.post("/complete", status_code=status.HTTP_200_OK)
def complete_today_goal(uid: str, is_completed: bool, date: Optional[str] = None):
    logger.info(f"[complete_today_goal] 요청 수신 - uid: {uid}, is_completed: {is_completed}")
    user_id = get_user_id_by_uid(uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")

    now = get_now_kst()
    target_date = datetime.strptime(date, "%Y-%m-%d").date() if date else now.date()

    if not get_goal_by_date(user_id, target_date):
        raise HTTPException(status_code=404, detail="해당 날짜의 목표가 존재하지 않습니다.")

    update_goal_completion(user_id, target_date, is_completed)
    return {"message": f"목표 완료 상태가 {'완료' if is_completed else '미완료'}로 변경되었습니다."}


def calculate_goal_progress(goals: List[Goal]) -> int:
    if not goals:
        return 0
    return round(sum(g.is_completed for g in goals) / len(goals) * 100)


def build_goal_calendar(goals: List[Goal], year: int, month: int) -> Dict[str, Optional[bool]]:
    _, last_day = calendar.monthrange(year, month)
    calendar_dict = {}

    goal_map = {goal.date: goal.is_completed for goal in goals}

    for day in range(1, last_day + 1):
        current_date = date(year, month, day).strftime("%Y-%m-%d")
        calendar_dict[current_date] = goal_map.get(current_date, None)

    return calendar_dict


@router.get("/summary", response_model=GoalSummaryResponse)
def get_goal_summary(uid: str, year: int, month: int):
    user_id = get_user_id_by_uid(uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")

    goals = get_monthly_goals(user_id, year, month)

    total = len(goals)
    completed = sum(1 for g in goals if g.is_completed)
    goal_progress = round((completed / total) * 100) if total > 0 else 0

    calendar_data = build_goal_calendar(goals, year, month)

    return {
        "goal_progress": goal_progress,
        "calendar": calendar_data
    }


@router.get("/date", response_model=GoalResponse)
def get_daily_goal(uid: str, date: date = Query(..., description="YYYY-MM-DD")):
    user_id = get_user_id_by_uid(uid)
    if user_id is None:
        raise HTTPException(status_code=404, detail="사용자 정보를 찾을 수 없습니다.")

    goal = get_goal_by_date(user_id, date)

    if not goal:
        raise HTTPException(status_code=404, detail="해당 날짜의 목표가 존재하지 않습니다.")

    return goal