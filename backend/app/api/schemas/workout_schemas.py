"""
Pydantic schemas for Workout API endpoints.
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import date, time


class WorkoutCreate(BaseModel):
    """Schema for creating a workout."""
    user_id: int
    date: date
    title: str = Field(..., min_length=1, max_length=200)
    activity_type: str = Field(..., description="Activity type: running, cycling, swimming, strength_training")
    duration_minutes: int = Field(..., gt=0, description="Duration in minutes")
    start_time: Optional[time] = None
    notes: Optional[str] = None


class WorkoutUpdate(BaseModel):
    """Schema for updating a workout."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    activity_type: Optional[str] = None
    duration_minutes: Optional[int] = Field(None, gt=0)
    start_time: Optional[time] = None
    date: Optional[date] = None
    notes: Optional[str] = None


class WorkoutResponse(BaseModel):
    """Schema for workout response."""
    id: int
    user_id: int
    date: str
    title: str
    activity_type: str
    duration_minutes: int
    estimated_calories: float
    start_time: Optional[str] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True
