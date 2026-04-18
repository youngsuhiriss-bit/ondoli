# CapstoneProject/routers.py

from fastapi import APIRouter
from .auth_api import router as auth_router
from .settings_api import router as settings_router
from .self_check_api import router as self_check_router
from .ondori_api import router as ondori_router
from .guardian_daily_report_api import router as guardian_daily_report_router
from .guardian_weekly_report_api import router as guardian_weekly_report_router


router = APIRouter()

router.include_router(auth_router, tags=["auth"])
router.include_router(ondori_router, tags=["ondori"])
router.include_router(settings_router, tags=["settings"])
router.include_router(self_check_router, tags=["self-check"])
router.include_router(guardian_daily_report_router, tags=["guardian"])
router.include_router(guardian_weekly_report_router, tags=["guardian"])

