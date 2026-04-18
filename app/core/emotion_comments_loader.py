# app/core/emotion_comments_loader.py

import os
import yaml
import random
import logging
logger = logging.getLogger(__name__)

_comments_cache = None

def clear_emotion_cache():
    global _comments_cache
    _comments_cache = None

def load_emotion_comments() -> dict:
    global _comments_cache
    if _comments_cache is None:
        dir_path = os.path.dirname(__file__)
        path = os.path.join(dir_path, "..", "resources", "emotion_comments.yaml")
        path = os.path.abspath(path)

        try:
            with open(path, encoding="utf-8") as f:
                _comments_cache = yaml.safe_load(f)
        except Exception as e:
            _comments_cache = {}

    return _comments_cache

def get_emotion_comment(emotion: str) -> str:
    data = load_emotion_comments()

    logger.info(f"[emotion_comment] emotion: '{emotion}'")
    logger.info(f"[emotion_comment] available keys: {list(data.keys())}")
    
    comments = data.get(emotion)
    if not comments:
        logger.info(f"[emotion_comment] No comments found for emotion: {emotion}")
        return None

    return random.choice(comments)