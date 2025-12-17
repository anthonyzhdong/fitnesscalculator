from typing import List
from app.core.types import UserProfile, Exercise, CalorieResult, Sex, ActivityLevel, Goal, ActivityType, MacroResult

# maybe need to turn macros into a object if this area expands


# Activity level multipliers (how active you are during the day)
ACTIVITY_MULTIPLIERS = {
    ActivityLevel.SEDENTARY: 1.2,
    ActivityLevel.LIGHTLY_ACTIVE: 1.375,
    ActivityLevel.MODERATELY_ACTIVE: 1.55,
    ActivityLevel.VERY_ACTIVE: 1.725,
}

# Exercise intensity in MET values (Metabolic Equivalent)
# MET = how many times resting metabolic rate
EXERCISE_METS = {
    ActivityType.RUNNING: 10.0,
    ActivityType.CYCLING: 8.0,
    ActivityType.SWIMMING: 8.0,
    ActivityType.STRENGTH_TRAINING: 4.5,
}

# Goal adjustments (calories to add/subtract) #NEED TO GET CLARIFICATION ON THIS ----------------------------------------------------
# maybe this should be adjusted with target weight and x amount of weeks then decide surplus/deficit calculation?
GOAL_ADJUSTMENTS = {
    Goal.AGGRESSIVE_DEFICIT: -500,  
    Goal.MODERATE_DEFICIT: -250,
    Goal.MAINTAIN: 0,   
    Goal.MODERATE_SURPLUS: 250,    
    Goal.AGGRESSIVE_SURPLUS: 500, 
}

def calculate_macros(target_calories: float, protein_percent: float, carbohydrate_percent: float, fat_percent: float) -> MacroResult:
    """
    Calculate macronutrients in grams.
    
    Args:
        target_calories: Total daily calorie target
        protein_percent: Percentage of calories from protein
        fat_percent: Percentage of calories from fat
        carb_percent: Percentage of calories from carbs
    """
    # Validate sum (defensive programming)
    total = protein_percent + fat_percent + carbohydrate_percent
    if abs(total - 100.0) > 0.01:
        raise ValueError(f"Macro percentages must sum to 100%, got {total}%")
    
    # Calculate calories from each macro
    protein_calories = target_calories * (protein_percent / 100)
    fat_calories = target_calories * (fat_percent / 100)
    carb_calories = target_calories * (carbohydrate_percent / 100)
    
    # Convert to grams
    protein_g = protein_calories / 4
    fat_g = fat_calories / 9
    carb_g = carb_calories / 4
    
    return MacroResult(
        protein_g=round(protein_g, 1),
        fat_g=round(fat_g, 1),
        carbs_g=round(carb_g, 1)
    )

def calculate_daily_calories(profile: UserProfile, exercises: List[Exercise] = None, protein_percent: float = None, fat_percent: float = None, carbohydrate_percent: float = None) -> CalorieResult:
    if exercises is None:
        exercises = []

    bmr = calculate_bmr(profile)

    activity_multiplier = ACTIVITY_MULTIPLIERS[profile.activity_level]
    daily_calories = bmr * activity_multiplier

    exercise_calories = calculate_exercise_calories(exercises, profile.weight_kg)

    subtotal = daily_calories + exercise_calories
    total_with_digestion = subtotal / 0.9 # 10% for Thermic Effect of Food

    goal_adjustment = GOAL_ADJUSTMENTS[profile.goal]
    final_calories = total_with_digestion + goal_adjustment

    breakdown = {
        "bmr": round(bmr, 1),
        "activity_multiplier": activity_multiplier,
        "daily_calories": round(daily_calories, 1),
        "exercise_calories": round(exercise_calories, 1),
        "subtotal": round(subtotal, 1),
        "digestion_addition": round(total_with_digestion - subtotal, 1),
        "total_before_goal": round(total_with_digestion, 1),
        "goal_adjustment": goal_adjustment,
        "final_calories": round(final_calories)
    }
    macros = None
    if protein_percent is not None and fat_percent is not None and carbohydrate_percent is not None:
        macros = calculate_macros(final_calories, protein_percent, carbohydrate_percent, fat_percent)
        # Add macros to breakdown for transparency
        breakdown["protein_g"] = macros.protein_g
        breakdown["fat_g"] = macros.fat_g
        breakdown["carbohydrate_g"] = macros.carbs_g

    return CalorieResult(
        total_calories=round(final_calories),
        breakdown=breakdown,
        macros=macros  # ← Include macros in result!
    )

def calculate_bmr(profile: UserProfile) -> float:
    """
    Calculate Basal Metabolic Rate using Mifflin-St Jeor equation.
    
    This is the most accurate formula for general population.
    
    Formula:
        Male:   BMR = (10 × weight_kg) + (6.25 × height_cm) - (5 × age) + 5
        Female: BMR = (10 × weight_kg) + (6.25 × height_cm) - (5 × age) - 161
    """
    base = (10 * profile.weight_kg) + (6.25 * profile.height_cm) - (5 * profile.age)

    if(profile.sex == Sex.MALE):
        bmr = base + 5
    else:
        bmr = base - 161
    return bmr

def calculate_exercise_calories(exercises: List[Exercise], weight_kg: float) -> float:
    """
    Calculate calories burned from exercises.
    
    Formula: MET × weight_kg × duration_hours
    
    Args:
        exercises: List of exercises
        weight_kg: User's weight
    
    Returns:
        Total calories burned
    """
    total = 0
    for exercise in exercises:
        met = EXERCISE_METS[exercise.activity_type]
        duration_hours = exercise.duration_minutes / 60
        calories = met * weight_kg * duration_hours
        total += calories
    return total