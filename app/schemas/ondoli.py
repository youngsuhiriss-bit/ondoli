# app/schemas/ondoli.py

from pydantic import BaseModel

class UploadRequest(BaseModel):
    file_name: str
    file_type: str

class SaveFileRequest(BaseModel):
    uid: str
    s3_key: str