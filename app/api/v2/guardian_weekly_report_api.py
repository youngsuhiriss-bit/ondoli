from fastapi import APIRouter, HTTPException
from typing import List
from pydantic import BaseModel
from google.cloud import firestore
from datetime import datetime, timedelta
from openai import OpenAI

API_KEY = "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"
client = OpenAI(api_key=API_KEY)

router = APIRouter()
db = firestore.Client()


class WeeklyReportRequest(BaseModel):
    guardian_uid: str
    end_date: str


def get_senior_id_by_guardian_uid(uid: str) -> str:
    query = db.collection("users").where("uid", "==", uid).where("role", "==", "guardian").limit(1)
    docs = list(query.stream())
    if not docs:
        raise HTTPException(status_code=404, detail="해당 보호자(uid)의 정보가 없습니다.")

    senior_id = docs[0].to_dict().get("senior_id")
    if not senior_id:
        raise HTTPException(status_code=404, detail="연결된 노인 정보(senior_id)가 없습니다.")
    return senior_id


@router.post("/api/guardian/weekly-report")
def generate_weekly_report(request: WeeklyReportRequest):
    uid = request.guardian_uid
    end_date = request.end_date
    senior_id = get_senior_id_by_guardian_uid(uid)

    end = datetime.strptime(end_date, "%Y-%m-%d")
    start = end - timedelta(days=6)
    date_list = [(start + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]

    daily_ref = db.collection("guardian_reports").document(senior_id).collection("daily")
    emotion_stats = {"positive": 0, "neutral": 0, "negative": 0}
    emotion_line = []

    status_history = {"meal": [], "sleep": [], "activity": []}

    weekday_map = {}

    for date in date_list:
        emotion_doc = (
            db.collection("dep_risk_result")
            .document(senior_id)
            .collection("emotion_analysis")
            .document(date)
            .get()
        )
        if emotion_doc.exists:
            emotion_data = emotion_doc.to_dict()
            sentiment_score = emotion_data.get("sentiment_score", {})
            emotion_stats["negative"] += sentiment_score.get("negative", 0)
            emotion_stats["neutral"] += sentiment_score.get("neutral", 0)
            emotion_stats["positive"] += sentiment_score.get("positive", 0)
            score = 100 - sentiment_score.get("negative", 0)
        else:
            score = 0

        emotion_line.append({
            "date": date,
            "score": score
        })

        daily_doc = daily_ref.document(date).get()
        if daily_doc.exists:
            daily_data = daily_doc.to_dict()
            status = daily_data.get("status", {})
            weekday = daily_data.get("weekday")

            # status_history["meal"].append(status.get("meal", ""))
            # status_history["sleep"].append(status.get("sleep", ""))
            # status_history["activity"].append(status.get("activity", ""))
            if weekday:
                weekday_map[date] = weekday
                if status.get("meal"):
                    status_history["meal"].append((weekday, status["meal"]))
                if status.get("sleep"):
                    status_history["sleep"].append((weekday, status["sleep"]))
                if status.get("activity"):
                    status_history["activity"].append((weekday, status["activity"]))

    def summarize_status(key: str, values: List[str]) -> str:

        if not any(values):
            return ""
        weekday_values = [f"{wday}: {val}" for wday, val in values]
        
        prompt = f"""
다음은 하루 단위로 기록된 '{key}' 상태입니다. 요일별 기록이 포함되어 있으며, 시간 흐름(변화 추이)을 파악할 수 있도록 작성되었습니다.

{chr(10).join(f"- {v}" for v in weekday_values)}

상태 값은 다음 기준에 따라 해석해 주세요.

■ 식사 상태
- good: 하루 식사를 규칙적으로 잘 챙겨 드신 경우
- fair: 일부 식사를 거르셨지만 죽, 빵, 간식 등으로 어느 정도 보충하신 경우
- poor: 식사를 대부분 거르거나 거의 드시지 않은 경우

■ 수면 상태
- good: 충분한 수면을 취하고 숙면을 하신 경우 (6~8시간)
- fair: 수면이 부족하거나 중간에 깼지만 일정 시간 주무신 경우 (4~6시간)
- poor: 거의 못 주무셨거나 불면을 겪은 경우 (4시간 미만)

■ 운동 상태
- good: 산책, 외출, 운동 등 비교적 활발한 신체 활동을 하신 경우
- fair: 가벼운 외출, 집안일, 실내 활동 등을 하신 경우
- poor: 대부분 실내에서 쉬며 활동이 거의 없었던 경우

위의 기준을 바탕으로 상태값을 추측하지 말고, **가능한 한 행동 중심의 구체적인 문장**으로 요약해 주세요.

반드시 '금요일', '토요일', '일요일'처럼 실제 요일만 사용해 주세요.

요약 작성 시 조건은 다음과 같습니다:

1. 시간 흐름이 반영되도록 요약해 주세요. (예: "화요일부터 수요일까지 상태가 나빠졌고, 금요일에는 다소 회복되었습니다.")
2. '초반', '중반', '마지막' 같은 모호한 표현 대신 '월요일', '수요일', '금요일' 등 구체적인 **요일**을 사용해 주세요.
3. 'good', 'fair', 'poor' 또는 '좋음', '보통', '나쁨' 같은 평가 단어는 사용하지 마시고, 실제 상태를 묘사해 주세요.
4. '노인분', '이용자분' 같은 호칭은 생략하고, 존댓말로 자연스럽게 서술해 주세요.
5. **2~3문장**으로 간결하게 작성해 주세요.
6. 마지막 문장에는 전반적인 경향성을 요약하는 내용을 포함해 주세요. (예: "전반적으로 상태가 일정하지 않았고, 회복과 불안정이 반복된 한 주였습니다.")

"""
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "당신은 노인의 주간 상태를 보호자에게 정중하게 요약해주는 AI입니다."},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content.strip()

    status_final = {
        "meal": summarize_status("식사", status_history["meal"]),
        "sleep": summarize_status("수면", status_history["sleep"]),
        "activity": summarize_status("운동", status_history["activity"]),
    }

    total = sum(emotion_stats.values())
    emotion_ratio = {k: round((v / total) * 100, 1) if total > 0 else 0.0 for k, v in emotion_stats.items()}

    weekly_data = {
        "period": f"{start.strftime('%Y-%m-%d')}~{end.strftime('%Y-%m-%d')}",
        "emotion_ratio": emotion_ratio,
        "emotion_line": sorted(emotion_line, key=lambda x: x["date"]),
        "status_summary": status_final
    }

    weekly_ref = db.collection("guardian_reports").document(senior_id).collection("weekly").document(end_date)
    weekly_ref.set(weekly_data)

    return {"message": "주간 리포트가 저장되었습니다.", "data": weekly_data}


@router.get("/api/guardian/weekly-report")
def list_weekly_reports(guardian_uid: str):
    senior_id = get_senior_id_by_guardian_uid(guardian_uid)
    weekly_ref = db.collection("guardian_reports").document(senior_id).collection("weekly")
    weekly_docs = weekly_ref.stream()

    def get_week_of_month(end_date_str):
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
        year = end_date.year
        month = end_date.month
        first_day_of_month = datetime(year, month, 1)
        first_day_weekday = first_day_of_month.weekday()
        first_sunday_offset = (6 - first_day_weekday + 1) if first_day_weekday != 6 else 1
        week = ((end_date.day - first_sunday_offset) // 7) + 1
        return f"{year}년 {month}월 {week}주차"

    weekly_list = []
    for doc in weekly_docs:
        data = doc.to_dict()
        period = data.get("period", "")
        if "~" in period:
            start_date, end_date = period.split("~")
            week_name = get_week_of_month(end_date)
        else:
            start_date = end_date = ""
            week_name = ""

        weekly_list.append({
            "start_date": start_date,
            "end_date": end_date,
            "week": week_name
        })

    weekly_list = sorted(weekly_list, key=lambda x: x["end_date"], reverse=True)

    return {"weekly_reports": weekly_list}


@router.get("/api/guardian/weekly-report/{guardian_uid}/{end_date}")
def get_weekly_report_detail(guardian_uid: str, end_date: str):
    senior_id = get_senior_id_by_guardian_uid(guardian_uid)
    doc_ref = db.collection("guardian_reports").document(senior_id).collection("weekly").document(end_date)
    doc = doc_ref.get()

    if not doc.exists:
        raise HTTPException(status_code=404, detail="주간 리포트가 존재하지 않습니다.")

    return doc.to_dict()
