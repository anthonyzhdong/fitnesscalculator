from app.core import UserProfile, Exercise, Sex, ActivityLevel, Goal, calculate_daily_calories

# Create a user profile
profile = UserProfile(
    age=21,
    sex=Sex.MALE,
    height_cm=175,
    weight_kg=70,
    activity_level=ActivityLevel.LIGHTLY_ACTIVE,
    goal=Goal.MAINTAIN
)
print("=" * 50)
print("REST DAY (No Exercise)")
print("=" * 50)

result = calculate_daily_calories(profile)
print(f"\n🎯 You need: {result.total_calories} calories today\n")
print("Breakdown:")
print(f"  BMR: {result.breakdown['bmr']} kcal")
print(f"  Daily activity: {result.breakdown['daily_calories']} kcal")
print(f"  Exercise: {result.breakdown['exercise_calories']} kcal")
print(f"  Goal adjustment: {result.breakdown['goal_adjustment']} kcal")

# ======================
# Example 2: With one exercise
# ======================
print("\n" + "=" * 50)
print("TRAINING DAY (30 min moderate run)")
print("=" * 50)

exercises = [
    Exercise(activity_type="running", duration_minutes=30)
]

result_with_exercise = calculate_daily_calories(profile, exercises, 30,20,50)
print(f"\n🎯 You need: {result_with_exercise.total_calories} calories today\n")
print("Breakdown:")
print(f"  BMR: {result_with_exercise.breakdown['bmr']} kcal")
print(f"  Daily activity: {result_with_exercise.breakdown['daily_calories']} kcal")
print(f"  Exercise: {result_with_exercise.breakdown['exercise_calories']} kcal")
print(f"  Goal adjustment: {result_with_exercise.breakdown['goal_adjustment']}")
print(f"  Macros: {result_with_exercise.macros} kcal")
print(f"  Protein: {result_with_exercise.breakdown['protein_g']} g")
print(f"  Fat: {result_with_exercise.breakdown['fat_g']} g")
print(f"  carbohydrate: {result_with_exercise.breakdown['carbohydrate_g']} g")

# ======================
# Example 3: Multiple exercises (morning + evening)
# ======================
print("\n" + "=" * 50)
print("DOUBLE SESSION DAY")
print("=" * 50)

exercises_double = [
    Exercise(activity_type="running", duration_minutes=45),
    Exercise(activity_type="strength_training", duration_minutes=60)
]

result_double = calculate_daily_calories(profile, exercises_double, 20,20,60)
print(f"\n🎯 You need: {result_double.total_calories} calories today\n")
print("Breakdown:")
print(f"  BMR: {result_double.breakdown['bmr']} kcal")
print(f"  Daily activity: {result_double.breakdown['daily_calories']} kcal")
print(f"  Exercise: {result_double.breakdown['exercise_calories']} kcal")
print(f"  Goal adjustment: {result_double.breakdown['goal_adjustment']} kcal")
print(f"  Macros: {result_double.macros} kcal")
print(f"  Protein: {result_double.breakdown['protein_g']} g")
print(f"  Fat: {result_double.breakdown['fat_g']} g")
print(f"  carbohydrate: {result_double.breakdown['carbohydrate_g']} g")