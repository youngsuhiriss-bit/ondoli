# app/core/logger.py

import logging
import sys
import requests
from logging.handlers import RotatingFileHandler
from app.core.config import settings

class SlackWebhookHandler(logging.Handler):
    def __init__(self, webhook_url):
        super().__init__()
        self.webhook_url = webhook_url

    def emit(self, record):
        log_level = record.levelname
        emoji = "ℹ️"
        if log_level == "WARNING":
            emoji = "⚠️"
        elif log_level == "ERROR":
            emoji = "🔥"
        elif log_level == "CRITICAL":
            emoji = "🚨"
        
        log_entry = self.format(record)
        payload = {"text": f"{emoji} {log_entry}"}
        
        try:
            if self.webhook_url:
                requests.post(self.webhook_url, json=payload, timeout=5)
        except requests.RequestException:
            pass

def setup_logger():
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] - %(message)s"
    )

    # 로그 파일 10MB가 되면 새 파일로 교체, 최대 5개의 백업 파일 유지
    file_handler = RotatingFileHandler('app.log', maxBytes=10*1024*1024, backupCount=5, encoding='utf-8')
    file_handler.setFormatter(formatter)

    # 콘솔 핸들러
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    # 핸들러 중복 추가를 막기 위해 기존 핸들러 모두 제거
    if root_logger.hasHandlers():
        root_logger.handlers.clear()
    
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    if settings.SLACK_WEB_URL:
        slack_handler = SlackWebhookHandler(settings.SLACK_WEB_URL)
        # slack_handler.setLevel(logging.WARNING)
        slack_handler.setFormatter(formatter)
        root_logger.addHandler(slack_handler)

    logging.getLogger("uvicorn").handlers = root_logger.handlers
    logging.getLogger("uvicorn.access").handlers = root_logger.handlers
    logging.getLogger("uvicorn.error").propagate = False