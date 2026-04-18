# app/api/v1/routers.py

from fastapi import APIRouter
from app.api.v1.endpoints import emotion, symptom, dep_risk_weekly, report, goal, goal, care_report, self_check, guardian_self_check
router = APIRouter(prefix="/api")

# 노인 사용자
router.include_router(emotion.router, prefix="/depression-risk", tags=["depression-risk"])
router.include_router(symptom.router, prefix="/depression-risk", tags=["depression-risk"])
router.include_router(dep_risk_weekly.router, prefix="/depression-risk", tags=["depression-risk"])
router.include_router(report.router, prefix="/report", tags=["report"])
router.include_router(care_report.router, prefix="/care-report", tags=["care-report"])
router.include_router(goal.router, prefix="/goal", tags=["goal"])
router.include_router(self_check.router, prefix="/self-check", tags=["self-check"])

# 보호자
router.include_router(guardian_self_check.router, prefix="/guardian/self-check", tags=["guardian"])