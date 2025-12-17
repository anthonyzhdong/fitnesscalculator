"""
Pydantic schemas for User API endpoints.
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class UserCreate(BaseModel):
    """Schema for creating a user."""
    email: EmailStr
    age: int = Field(..., ge=10, le=120, description="Age in years")
    sex: str = Field(..., description="Sex: 'male' or 'female'")
    height_cm: float = Field(..., ge=100, le=250, description="Height in cm")
    current_weight: float = Field(..., ge=30, le=300, description="Current weight in kg")
    activity_level: str = Field(..., description="Activity level: sedentary, lightly_active, moderately_active, very_active")
    goal: str = Field(..., description="Goal: aggressive_deficit, moderate_deficit, maintain, moderate_surplus, aggressive_surplus")
    target_rate: float = Field(default=0.0, description="Target rate kg/week (e.g., -0.5 for weight loss)")
    protein_percent: float = Field(default=25.0, ge=10, le=70, description="Protein percentage")
    fat_percent: float = Field(default=30.0, ge=10, le=70, description="Fat percentage")
    carbohydrate_percent: float = Field(default=45.0, ge=10, le=70, description="Carbohydrate percentage")


class UserUpdate(BaseModel):
    """Schema for updating a user."""
    age: Optional[int] = Field(None, ge=10, le=120)
    height_cm: Optional[float] = Field(None, ge=100, le=250)
    current_weight: Optional[float] = Field(None, ge=30, le=300)
    activity_level: Optional[str] = None
    goal: Optional[str] = None
    target_rate: Optional[float] = None
    protein_percent: Optional[float] = Field(None, ge=10, le=70)
    fat_percent: Optional[float] = Field(None, ge=10, le=70)
    carbohydrate_percent: Optional[float] = Field(None, ge=10, le=70)


class MacroUpdate(BaseModel):
    """Schema for updating macro percentages."""
    protein_percent: float = Field(..., ge=10, le=70)
    fat_percent: float = Field(..., ge=10, le=70)
    carbohydrate_percent: float = Field(..., ge=10, le=70)


class WeightUpdate(BaseModel):
    """Schema for updating weight."""
    new_weight: float = Field(..., ge=30, le=300, description="New weight in kg")


class UserResponse(BaseModel):
    """Schema for user response."""
    id: int
    email: str
    age: int
    sex: str
    height_cm: float
    current_weight: float
    activity_level: str
    goal: str
    target_rate: float
    protein_percent: float
    fat_percent: float
    carbohydrate_percent: float
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True
