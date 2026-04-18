# app/crud/report.py

from typing import List, Optional
from google.cloud import firestore
from datetime import datetime, date
from app.db.firestore import get_firestore_client
from app.schemas.report import Report, ReportSummary

db = get_firestore_client()

def save_report(report: Report):
    doc_id = report.created_at.strftime('%Y-%m-%d')
    doc_ref = (
        db.collection("reports")
        .document(report.user_id)
        .collection("diary")
        .document(doc_id)
    )
    doc_ref.set(report.dict())

def get_reports_by_user_id(user_id: str) -> List[ReportSummary]:
    query = (
        db.collection("reports")
        .document(user_id)
        .collection("diary")
        .order_by("created_at", direction=firestore.Query.DESCENDING)
    )
    docs = query.stream()

    reports = []
    for doc in docs:
        data = doc.to_dict()
        reports.append(ReportSummary(
            date=datetime.strptime(doc.id, "%Y-%m-%d").date(),
            title=data.get("title", "")
        ))
    return reports


def get_report_by_id(report_id: str) -> Optional[Report]:
    doc_ref = db.collection("reports").document(report_id)
    doc = doc_ref.get()
    return Report(**doc.to_dict()) if doc.exists else None


def get_report_by_date(user_id: str, date_str: str) -> Optional[Report]:
    doc_ref = (
        db.collection("reports")
        .document(user_id)
        .collection("diary")
        .document(date_str)
    )
    doc = doc_ref.get()
    return Report(**doc.to_dict()) if doc.exists else None