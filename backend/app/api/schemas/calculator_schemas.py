"""
Pydantic schemas for Calculator API endpoints.
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List


class CalculateRequest(BaseModel):
    """Schema for calculation request."""
    user_id: int
    date: str  # ISO format date
    custom_protein_percent: Optional[float] = Field(None, ge=10, le=70)
    custom_fat_percent: Optional[float] = Field(None, ge=10, le=70)
    custom_carb_percent: Optional[float] = Field(None, ge=10, le=70)


class MacroBreakdown(BaseModel):
    """Schema for macro breakdown."""
    protein_g: float
    fat_g: float
    carbs_g: float


class CalculateResponse(BaseModel):
    """Schema for calculation response."""
    total_calories: int
    breakdown: Dict[str, Any]
    macros: Optional[MacroBreakdown] = None


class DailySummaryResponse(BaseModel):
    """Schema for comprehensive daily summary."""
    date: str
    calculated: Dict[str, Any]
    stored_metric: Optional[Dict[str, Any]] = None
    workouts: List[Dict[str, Any]]
