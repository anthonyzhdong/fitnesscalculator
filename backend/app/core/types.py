from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict

class Sex(str, Enum):
    MALE = "male"
    FEMALE = "female"

class ActivityLevel(str, Enum):
    SEDENTARY = "sedentary" # desk job
    LIGHTLY_ACTIVE = "lightly_active" # some walking
    MODERATELY_ACTIVE = "moderately_active" # active job
    VERY_ACTIVE = "very_active" # physical labor

class Goal(str, Enum):
    MODERATE_DEFICIT = "moderate_deficit"
    AGGRESSIVE_DEFICIT = "aggressive_deficit"
    MAINTAIN = "maintain"
    MODERATE_SURPLUS = "moderate_surplus"
    AGGRESSIVE_SURPLUS = "aggressive_surplus"

class ActivityType(str, Enum):
    RUNNING = "running"
    CYCLING = "cycling"
    SWIMMING = "swimming"
    STRENGTH_TRAINING = "strength_training"

@dataclass
class MacroResult:
    """Macronutrient breakdown in grams."""
    protein_g: float
    fat_g: float
    carbs_g: float
    
    def __str__(self):
        return f"Protein: {self.protein_g}g | Fat: {self.fat_g}g | Carbs: {self.carbs_g}g"

@dataclass
class UserProfile:
    age: int
    sex: Sex
    height_cm: float
    weight_kg: float
    activity_level: ActivityLevel
    goal: Goal

    def __post_init__(self):
            """Validate inputs."""
            if not 10 <= self.age <= 120:
                raise ValueError(f"Age must be 10-120, got {self.age}")
            if not 30 <= self.weight_kg <= 300:
                raise ValueError(f"Weight must be 30-300 kg, got {self.weight_kg}")
            if not 100 <= self.height_cm <= 250:
                raise ValueError(f"Height must be 100-250 cm, got {self.height_cm}")
            
@dataclass
class Exercise:
    activity_type: ActivityType  # Changed from intensity to activity_type
    duration_minutes: int
    
    def __post_init__(self):
        if self.duration_minutes <= 0:
            raise ValueError("Duration must be positive")

@dataclass
class CalorieResult:
    """Result with complete breakdown."""
    total_calories: int
    breakdown: Dict[str, float]
    macros: Optional[MacroResult] = None
    
    def __str__(self):
        result = f"Daily Target: {self.total_calories} kcal"
        if self.macros:
            result += f"\n{self.macros}"
        return result
