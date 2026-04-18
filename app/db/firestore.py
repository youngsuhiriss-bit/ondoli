# app/db/firestore.py

from app.core.config import settings
from fastapi import HTTPException
import firebase_admin
from firebase_admin import credentials, firestore

key_path = settings.GOOGLE_APPLICATION_CREDENTIALS

if not firebase_admin._apps:
    cred = credentials.Certificate(key_path)
    firebase_admin.initialize_app(cred)

def get_firestore_client():
    return firestore.client()