"""
CalculatorService - orchestrates daily calorie and macro calculations.

This service brings together user data, workout data, and calculation logic
to produce daily metrics that are saved to the database.
"""
from typing import Optional, Tuple
from datetime import date
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.daily_metric import DailyMetric
from app.core.types import UserProfile, Exercise, CalorieResult
from app.core.calculator import calculate_daily_calories
from app.services.metric_service import MetricService
from app.services.workout_service import WorkoutService


class CalculatorService:
    """Service for orchestrating daily calorie and macro calculations."""

    def __init__(self, db: Session):
        """
        Initialize CalculatorService.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.metric_service = MetricService(db)
        self.workout_service = WorkoutService(db)

    def calculate_daily_totals(
        self,
        user_id: int,
        target_date: date,
        custom_macros: Optional[Tuple[float, float, float]] = None
    ) -> CalorieResult:
        """
        Calculate daily TDEE and macros for a user on a specific date.

        This method:
        1. Gets user profile data
        2. Gets all workouts for the target date
        3. Calculates BMR, NEAT, exercise calories, TDEE
        4. Applies goal adjustment
        5. Calculates macros

        Args:
            user_id: User ID
            target_date: Date to calculate for
            custom_macros: Optional custom macro percentages (protein%, fat%, carb%)
                          If None, uses user's default macro preferences

        Returns:
            CalorieResult with total calories, breakdown, and macros

        Raises:
            ValueError: If user not found
        """
        # Get user
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError(f"User with id {user_id} not found")

        # Convert database user to UserProfile
        profile = UserProfile(
            age=user.age,
            sex=user.sex,
            height_cm=user.height_cm,
            weight_kg=user.current_weight,
            activity_level=user.activity_level,
            goal=user.goal
        )

        # Get workouts for the date
        workouts = self.workout_service.get_workouts_by_date(user_id, target_date)

        # Convert workouts to Exercise objects
        exercises = [
            Exercise(
                activity_type=w.activity_type,
                duration_minutes=w.duration_minutes
            )
            for w in workouts
        ]

        # Determine macro percentages
        if custom_macros:
            protein_percent, fat_percent, carb_percent = custom_macros
            # Validate custom macros
            total = protein_percent + fat_percent + carb_percent
            if abs(total - 100.0) > 0.01:
                raise ValueError(f"Macro percentages must sum to 100%, got {total}%")
        else:
            protein_percent = user.protein_percent
            fat_percent = user.fat_percent
            carb_percent = user.carbohydrate_percent

        # Calculate daily calories and macros
        result = calculate_daily_calories(
            profile=profile,
            exercises=exercises,
            protein_percent=protein_percent,
            fat_percent=fat_percent,
            carbohydrate_percent=carb_percent
        )

        return result

    def save_daily_metric(
        self,
        user_id: int,
        target_date: date,
        weight_kg: Optional[float] = None,
        custom_macros: Optional[Tuple[float, float, float]] = None,
        actual_calories_consumed: Optional[int] = None,
        notes: Optional[str] = None
    ) -> DailyMetric:
        """
        Calculate and save daily metric to database.

        If a metric already exists for this date, it will be updated.

        Args:
            user_id: User ID
            target_date: Date
            weight_kg: User's weight for this date. If None, uses current_weight from user profile
            custom_macros: Optional custom macro percentages (protein%, fat%, carb%)
            actual_calories_consumed: Optional actual calories consumed
            notes: Optional notes

        Returns:
            Created or updated DailyMetric instance

        Raises:
            ValueError: If user not found
        """
        # Get user
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError(f"User with id {user_id} not found")

        # Use provided weight or current weight
        if weight_kg is None:
            weight_kg = user.current_weight

        # Calculate daily totals
        result = self.calculate_daily_totals(
            user_id=user_id,
            target_date=target_date,
            custom_macros=custom_macros
        )

        # Extract breakdown components
        breakdown = result.breakdown
        bmr_calories = breakdown['bmr']
        neat_calories = breakdown['daily_calories'] - bmr_calories  # NEAT = daily_calories - BMR
        exercise_calories = breakdown['exercise_calories']
        tdee_calories = breakdown['total_before_goal']
        goal_adjustment = breakdown['goal_adjustment']
        target_calories = result.total_calories

        # Extract macros
        macros = result.macros
        protein_g = macros.protein_g if macros else 0.0
        fat_g = macros.fat_g if macros else 0.0
        carbohydrate_g = macros.carbs_g if macros else 0.0

        # Check if metric already exists
        existing_metric = self.metric_service.get_metric_by_date(user_id, target_date)

        if existing_metric:
            # Update existing metric
            updated_metric = self.metric_service.update_metric(
                metric_id=existing_metric.id,
                weight_kg=weight_kg,
                bmr_calories=bmr_calories,
                neat_calories=neat_calories,
                exercise_calories=exercise_calories,
                tdee_calories=tdee_calories,
                goal_adjustment=goal_adjustment,
                target_calories=target_calories,
                caloric_target=int(target_calories),
                protein_g=int(protein_g),
                fat_g=int(fat_g),
                carbohydrate_g=int(carbohydrate_g),
                actual_calories_consumed=actual_calories_consumed,
                notes=notes
            )
            return updated_metric
        else:
            # Create new metric
            new_metric = self.metric_service.create_daily_metric(
                user_id=user_id,
                date=target_date,
                weight_kg=weight_kg,
                bmr_calories=bmr_calories,
                neat_calories=neat_calories,
                exercise_calories=exercise_calories,
                tdee_calories=tdee_calories,
                goal_adjustment=goal_adjustment,
                target_calories=target_calories,
                protein_g=protein_g,
                fat_g=fat_g,
                carbohydrate_g=carbohydrate_g,
                actual_calories_consumed=actual_calories_consumed,
                notes=notes
            )
            return new_metric

    def recalculate_metric(
        self,
        user_id: int,
        target_date: date,
        custom_macros: Optional[Tuple[float, float, float]] = None
    ) -> DailyMetric:
        """
        Recalculate an existing daily metric.

        Useful when:
        - User's profile changes (weight, activity level, goal, macro preferences)
        - Workouts are added/removed/updated for the date
        - You want to recalculate with custom macros

        Args:
            user_id: User ID
            target_date: Date
            custom_macros: Optional custom macro percentages

        Returns:
            Updated DailyMetric instance

        Raises:
            ValueError: If metric not found for this date
        """
        # Check if metric exists
        existing_metric = self.metric_service.get_metric_by_date(user_id, target_date)
        if not existing_metric:
            raise ValueError(
                f"No metric found for user {user_id} on {target_date.isoformat()}. "
                f"Use save_daily_metric() to create a new metric."
            )

        # Recalculate (preserve existing weight, actual_calories, and notes)
        return self.save_daily_metric(
            user_id=user_id,
            target_date=target_date,
            weight_kg=existing_metric.weight_kg,
            custom_macros=custom_macros,
            actual_calories_consumed=existing_metric.actual_calories_consumed,
            notes=existing_metric.notes
        )

    def get_daily_summary(self, user_id: int, target_date: date) -> dict:
        """
        Get a comprehensive daily summary including calculations and stored data.

        Args:
            user_id: User ID
            target_date: Date

        Returns:
            Dictionary with:
            - calculated: Fresh calculations (CalorieResult)
            - stored_metric: Stored DailyMetric (if exists)
            - workouts: List of workouts for the date

        Raises:
            ValueError: If user not found
        """
        # Calculate fresh totals
        calculated = self.calculate_daily_totals(user_id, target_date)

        # Get stored metric (if exists)
        stored_metric = self.metric_service.get_metric_by_date(user_id, target_date)

        # Get workouts
        workouts = self.workout_service.get_workouts_by_date(user_id, target_date)

        return {
            "date": target_date.isoformat(),
            "calculated": {
                "total_calories": calculated.total_calories,
                "breakdown": calculated.breakdown,
                "macros": {
                    "protein_g": calculated.macros.protein_g if calculated.macros else None,
                    "fat_g": calculated.macros.fat_g if calculated.macros else None,
                    "carbs_g": calculated.macros.carbs_g if calculated.macros else None,
                } if calculated.macros else None
            },
            "stored_metric": stored_metric.to_dict() if stored_metric else None,
            "workouts": [w.to_dict() for w in workouts]
        }
