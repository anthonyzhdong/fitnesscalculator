"""
User model - stores user profile and settings.
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Enum
from sqlalchemy.sql import func
from datetime import datetime
import enum

from app.database.config import Base


class SexEnum(str, enum.Enum):
    """Sex enum for database."""
    MALE = "male"
    FEMALE = "female"


class ActivityLevelEnum(str, enum.Enum):
    """Activity level enum for database."""
    SEDENTARY = "sedentary"
    LIGHTLY_ACTIVE = "lightly_active"
    MODERATELY_ACTIVE = "moderately_active"
    VERY_ACTIVE = "very_active"


class GoalEnum(str, enum.Enum):
    """Goal enum for database."""
    MODERATE_DEFICIT = "moderate_deficit"
    AGGRESSIVE_DEFICIT = "aggressive_deficit"
    MAINTAIN = "maintain"
    MODERATE_SURPLUS = "moderate_surplus"
    AGGRESSIVE_SURPLUS = "aggressive_surplus"
    


class User(Base):
    """
    User table - stores user profile information.
    
    Based on PRD Section 5.2: Core Data Models
    """
    __tablename__ = "users"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # User Info
    email = Column(String, unique=True, index=True, nullable=False)
    
    # Biometric Data
    age = Column(Integer, nullable=False)
    sex = Column(Enum(SexEnum), nullable=False)
    height_cm = Column(Float, nullable=False)
    current_weight = Column(Float, nullable=False)  # Updated regularly
    
    # Activity & Goals
    activity_level = Column(Enum(ActivityLevelEnum), nullable=False, default=ActivityLevelEnum.LIGHTLY_ACTIVE)
    goal = Column(Enum(GoalEnum), nullable=False, default=GoalEnum.MAINTAIN)
    target_rate = Column(Float, nullable=False, default=0.0)  # kg/week (e.g., -0.5 for weight loss)

    # Macros
    protein_percent = Column(Float, nullable=False, default=25.0)
    carbohydrate_percent = Column(Float, nullable=False, default = 45.0)
    fat_percent = Column(Float, nullable = False, default=30.0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, weight={self.current_weight}kg, goal={self.goal.value})>"
    
    def validate_macro_percentages(self):
        for name, value in [
            ("protein", self.protein_percent),
            ("fat", self.fat_percent),
            ("carbohydrate", self.carbohydrate_percent)
        ]:
            if not 10 <= value <= 70:
                raise ValueError(f"{name.capitalize()} percent must be 10-70%, got {value}%")
        total = self.protein_percent + self.fat_percent + self.carbohydrate_percent
        if abs(total - 100) > 0.01:
            raise ValueError(
                f"Macro percentages must sum to 100%, got {total}% "
                f"(protein={self.protein_percent}%, fat={self.fat_percent}%, carb={self.carbohydrate_percent}%)"
            )
        # can add more validations in here e.g. 30% must be carbs
        return True
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "email": self.email,
            "age": self.age,
            "sex": self.sex.value,
            "height_cm": self.height_cm,
            "current_weight": self.current_weight,
            "activity_level": self.activity_level.value,
            "goal": self.goal.value,
            "target_rate": self.target_rate,
            "protein_percent": self.protein_percent,        
            "fat_percent": self.fat_percent,                    
            "carbohydrate_percent": self.carbohydrate_percent,   
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }