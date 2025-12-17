"""
Workout model - stores scheduled workouts.
"""
from sqlalchemy import Column, Integer, String, Float, Date, Time, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship
import enum

from app.database.config import Base

class ActivityTypeEnum(str, enum.Enum):
    """Activity type enum for database."""
    RUNNING = "running"
    CYCLING = "cycling"
    SWIMMING = "swimming"
    STRENGTH_TRAINING = "strength_training"

class Workout(Base):
    """
    Workout table - stores user's scheduled workouts.
    
    Based on PRD Section 5.2: Core Data Models
    """
    __tablename__ = "workouts"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign Key
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Workout Details
    date = Column(Date, nullable=False, index=True)
    start_time = Column(Time, nullable=True)  # Optional
    duration_minutes = Column(Integer, nullable=False)
    
    # Activity Info
    title = Column(String, nullable=False)  # e.g., "Morning Run"
    activity_type = Column(SQLEnum(ActivityTypeEnum), nullable=False)
    estimated_calories = Column(Float, nullable=False)
    
    # Optional Notes
    notes = Column(Text, nullable=True)
    
    # Relationship
    user = relationship("User", backref="workouts")
    
    def __repr__(self):
        return f"<Workout(id={self.id}, user_id={self.user_id}, title={self.title}, date={self.date})>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "date": self.date.isoformat(),
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "duration_minutes": self.duration_minutes,
            "title": self.title,
            "activity_type": self.activity_type,
            "estimated_calories": self.estimated_calories,
            "notes": self.notes,
        }