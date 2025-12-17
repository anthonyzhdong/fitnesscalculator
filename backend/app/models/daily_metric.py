"""
Daily Metrics model - stores daily weight and calorie tracking.
"""
from sqlalchemy import Column, Integer, Float, Date, ForeignKey, Text, UniqueConstraint, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.config import Base


class DailyMetric(Base):
    """
    Daily Metrics table - stores daily weight and nutrition tracking.
    
    Based on PRD Section 5.2: Core Data Models
    """
    __tablename__ = "daily_metrics"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign Key
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Date (one entry per user per day)
    date = Column(Date, nullable=False, index=True)
    
    # Weight Tracking
    weight_kg = Column(Float, nullable=False)
    
    # Calorie Tracking
    caloric_target = Column(Integer, nullable=False)  # Calculated target
    actual_calories_consumed = Column(Integer, nullable=True)  # User input
    bmr_calories = Column(Float, nullable=False)
    neat_calories = Column(Float, nullable=False)
    exercise_calories = Column(Float, nullable=False)
    tdee_calories = Column(Float, nullable=False)
    goal_adjustment = Column(Integer, nullable=False)
    target_calories = Column(Float, nullable=False)

    protein_g = Column(Float, nullable = False)
    fat_g= Column(Float, nullable = False)
    carbohydrate_g = Column(Float, nullable = False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Optional Notes
    notes = Column(Text, nullable=True)
    
    # Relationship
    user = relationship("User", backref="daily_metrics")
    
    # Constraint: One entry per user per day
    __table_args__ = (
        UniqueConstraint('user_id', 'date', name='unique_user_date'),
    )
    
    def __repr__(self):
        return f"<DailyMetric(id={self.id}, user_id={self.user_id}, date={self.date}, weight={self.weight_kg}kg)>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "date": self.date.isoformat(),
            "weight_kg": self.weight_kg,
            "caloric_target": self.caloric_target,
            "actual_calories_consumed": self.actual_calories_consumed,
            "protein_g": self.protein_g,
            "fat_g": self.fat_g,
            "carbohydrate_g": self.carbohydrate_g,
            "notes": self.notes,
        }