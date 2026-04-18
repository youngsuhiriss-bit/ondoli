# app/main.py

import logging
import os
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.api.v1.routers import router as v1_router
from app.api.v2.routers import router as capstone_router
from app.core.logger import setup_logger

logger = logging.getLogger("uvicorn")

class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_size: int, logger: logging.Logger):
        super().__init__(app)
        self.max_size = max_size
        self.logger = logger

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.method in ["POST", "PUT", "PATCH"]:
            logger.info(f"[Middleware] '{request.method} {request.url.path}' 요청 검사 시작")

            # 요청 헤더에서 Content-Length 값 확인 (요청 헤더는 자동 생성)
            content_length = request.headers.get('content-length')
            logger.info(f"[Middleware] 수신된 Content-Length: {content_length}")
            
            # Content-Length 값 검사
            if content_length is None:
                logger.warning("[Middleware] 거부: Content-Length 헤더가 없습니다.")
                return Response("Content-Length header required", status_code=411)
            
            elif not content_length.isdigit():
                logger.warning(f"[Middleware] 거부: 유효하지 않은 Content-Length 값: {content_length_str}")
                return Response("Invalid Content-Length header", status_code=400)
            
            elif int(content_length) > self.max_size:
                logger.warning(f"[Middleware] 거부: 요청 크기({content_length})가 최대 허용 크기({self.max_size})를 초과했습니다.")
                return Response("Request body too large", status_code=413)

            logger.info(f"[Middleware] 허용: 요청 크기({content_length})")
        
        return await call_next(request)

app = FastAPI()

setup_logger()

MAX_REQUEST_SIZE = 52428800
MAX_REQUEST_SIZE = 52428800
app.add_middleware(
    RequestSizeLimitMiddleware, 
    max_size=MAX_REQUEST_SIZE, 
    logger=logger
)

app.include_router(v1_router)
app.include_router(capstone_router)

os.makedirs("static/audio", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# if __name__ == "__main__":
#     uvicorn.run(
#         "app.main:app", 
#         host="0.0.0.0", 
#         port=8000, 
#         reload=True,
#         log_config=None
#     )