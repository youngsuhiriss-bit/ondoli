# # app/schemas/goal.py

from pydantic import BaseModel
from datetime import datetime, date
from typing import Dict, Optional

class Goal(BaseModel):
    user_id: str
    date: str
    topic: str  
    goal_id: str
    goal: str
    is_completed: bool = False
    created_at: datetime

class GoalCreateRequest(BaseModel):
    uid: str
    topic: str
    goal_id: str

class GoalResponse(BaseModel):
    goal: str
    is_completed: bool
    date: str

class GoalSummaryResponse(BaseModel):
    goal_progress: int
    calendar: Dict[str, Optional[bool]]