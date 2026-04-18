# app/core/time.py

from datetime import datetime, timezone, timedelta, date

KST = timezone(timedelta(hours=9))

def get_now_utc() -> datetime:
    """
    현재 시간을 UTC 기준으로 반환 (aware datetime)
    """
    return datetime.utcnow().replace(tzinfo=timezone.utc)

def get_now_kst() -> datetime:
    """
    현재 시간을 한국 시간(KST) 기준으로 반환
    """
    return get_now_utc().astimezone(KST)

def to_kst(dt: datetime) -> datetime:
    """
    주어진 datetime을 KST로 변환
    - naive datetime이면 UTC로 간주 후 변환
    - aware datetime이면 해당 시간대에서 KST로 변환
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(KST)

def to_utc(dt: datetime) -> datetime:
    """
    주어진 datetime을 UTC로 변환
    - naive datetime이면 KST로 간주 후 UTC로 변환
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=KST)
    return dt.astimezone(timezone.utc)

def get_week_label(input_date: date) -> str:
    week_start = input_date - timedelta(days=input_date.weekday())
    
    majority_month = (week_start + timedelta(days=3)).month

    first_day = date(week_start.year, majority_month, 1)
    first_monday = first_day - timedelta(days=first_day.weekday())

    week_num = 1
    current_monday = first_monday
    while current_monday < week_start:
        if (current_monday + timedelta(days=3)).month == majority_month:
            week_num += 1
        current_monday += timedelta(days=7)

    return f"{majority_month}월 {week_num}주차"