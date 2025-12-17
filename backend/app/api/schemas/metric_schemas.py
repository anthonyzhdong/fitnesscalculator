"""
Pydantic schemas for Metric API endpoints.
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import date


class MetricCreate(BaseModel):
    """Schema for creating/saving a daily metric."""
    user_id: int
    date: date
    weight_kg: Optional[float] = Field(None, ge=30, le=300, description="Weight in kg (uses user's current_weight if not provided)")
    custom_protein_percent: Optional[float] = Field(None, ge=10, le=70)
    custom_fat_percent: Optional[float] = Field(None, ge=10, le=70)
    custom_carb_percent: Optional[float] = Field(None, ge=10, le=70)
    actual_calories_consumed: Optional[int] = None
    notes: Optional[str] = None


class MetricUpdate(BaseModel):
    """Schema for updating a metric."""
    weight_kg: Optional[float] = Field(None, ge=30, le=300)
    actual_calories_consumed: Optional[int] = None
    notes: Optional[str] = None


class ActualCaloriesUpdate(BaseModel):
    """Schema for updating actual calories consumed."""
    actual_calories: int = Field(..., ge=0, description="Actual calories consumed")


class MetricResponse(BaseModel):
    """Schema for metric response."""
    id: int
    user_id: int
    date: str
    weight_kg: float
    bmr_calories: float
    neat_calories: float
    exercise_calories: float
    tdee_calories: float
    goal_adjustment: int
    target_calories: float
    protein_g: float
    fat_g: float
    carbohydrate_g: float
    actual_calories_consumed: Optional[int] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True


class WeightHistoryPoint(BaseModel):
    """Schema for weight history data point."""
    date: str
    weight_kg: float


class CalorieHistoryPoint(BaseModel):
    """Schema for calorie history data point."""
    date: str
    target_calories: float
    actual_calories_consumed: Optional[int] = None
