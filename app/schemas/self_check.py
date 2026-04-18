# app/schemas/self_check.py

from pydantic import BaseModel
from typing import List

class SelfCheckItem(BaseModel):
    date: str
    score: int

class SelfCheckDetail(BaseModel):
    date: str
    score: int
    binary_answers: List[int]
    
class SelfCheckOverviewResponse(BaseModel):
    all: List[SelfCheckItem]
    recent: List[SelfCheckItem]
    feedback: str
