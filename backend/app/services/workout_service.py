"""
WorkoutService - handles workout logging and exercise calorie calculations.
"""
from typing import List, Optional
from datetime import date, time
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.workout import Workout, ActivityTypeEnum
from app.models.user import User
from app.core.calculator import EXERCISE_METS


class WorkoutService:
    """Service for managing workout operations."""

    def __init__(self, db: Session):
        """
        Initialize WorkoutService.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_workout(
        self,
        user_id: int,
        date: date,
        title: str,
        activity_type: ActivityTypeEnum,
        duration_minutes: int,
        start_time: Optional[time] = None,
        notes: Optional[str] = None
    ) -> Workout:
        """
        Create a new workout with automatic calorie calculation.

        Args:
            user_id: User ID
            date: Workout date
            title: Workout title (e.g., "Morning Run")
            activity_type: Type of activity (running, cycling, etc.)
            duration_minutes: Duration in minutes
            start_time: Optional start time
            notes: Optional notes

        Returns:
            Created Workout instance

        Raises:
            ValueError: If user not found, invalid activity type, or duration <= 0
        """
        # Validate user exists
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError(f"User with id {user_id} not found")

        # Validate activity type
        if not isinstance(activity_type, ActivityTypeEnum):
            try:
                activity_type = ActivityTypeEnum(activity_type)
            except ValueError:
                valid_types = [e.value for e in ActivityTypeEnum]
                raise ValueError(f"Invalid activity_type. Must be one of: {valid_types}")

        # Validate duration
        if duration_minutes <= 0:
            raise ValueError(f"Duration must be positive, got {duration_minutes}")

        # Calculate estimated calories
        estimated_calories = self.calculate_workout_calories(
            user_id=user_id,
            activity_type=activity_type,
            duration_minutes=duration_minutes
        )

        # Create workout
        workout = Workout(
            user_id=user_id,
            date=date,
            title=title,
            activity_type=activity_type,
            duration_minutes=duration_minutes,
            start_time=start_time,
            estimated_calories=estimated_calories,
            notes=notes
        )

        try:
            self.db.add(workout)
            self.db.commit()
            self.db.refresh(workout)
            return workout
        except IntegrityError as e:
            self.db.rollback()
            raise ValueError(f"Database integrity error: {str(e)}")

    def get_workout_by_id(self, workout_id: int) -> Optional[Workout]:
        """
        Get a workout by ID.

        Args:
            workout_id: Workout ID

        Returns:
            Workout instance or None if not found
        """
        return self.db.query(Workout).filter(Workout.id == workout_id).first()

    def get_workouts_by_date(self, user_id: int, date: date) -> List[Workout]:
        """
        Get all workouts for a user on a specific date.

        Args:
            user_id: User ID
            date: Target date

        Returns:
            List of Workout instances
        """
        return (
            self.db.query(Workout)
            .filter(Workout.user_id == user_id, Workout.date == date)
            .order_by(Workout.start_time)
            .all()
        )

    def get_user_workouts(
        self,
        user_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Workout]:
        """
        Get workouts for a user within a date range.

        Args:
            user_id: User ID
            start_date: Optional start date (inclusive)
            end_date: Optional end date (inclusive)

        Returns:
            List of Workout instances ordered by date (most recent first)
        """
        query = self.db.query(Workout).filter(Workout.user_id == user_id)

        if start_date:
            query = query.filter(Workout.date >= start_date)
        if end_date:
            query = query.filter(Workout.date <= end_date)

        return query.order_by(Workout.date.desc(), Workout.start_time.desc()).all()

    def calculate_workout_calories(
        self,
        user_id: int,
        activity_type: ActivityTypeEnum,
        duration_minutes: int
    ) -> float:
        """
        Calculate calories burned for a workout using MET values.

        Formula: MET * weight_kg * duration_hours

        Args:
            user_id: User ID (to get current weight)
            activity_type: Type of activity
            duration_minutes: Duration in minutes

        Returns:
            Estimated calories burned (rounded to 1 decimal place)

        Raises:
            ValueError: If user not found or activity type invalid
        """
        # Get user's current weight
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError(f"User with id {user_id} not found")

        # Validate and get MET value
        if not isinstance(activity_type, ActivityTypeEnum):
            try:
                activity_type = ActivityTypeEnum(activity_type)
            except ValueError:
                valid_types = [e.value for e in ActivityTypeEnum]
                raise ValueError(f"Invalid activity_type. Must be one of: {valid_types}")

        met = EXERCISE_METS.get(activity_type)
        if met is None:
            raise ValueError(f"No MET value found for activity type: {activity_type.value}")

        # Calculate calories
        duration_hours = duration_minutes / 60
        calories = met * user.current_weight * duration_hours

        return round(calories, 1)

    def update_workout(self, workout_id: int, **updates) -> Workout:
        """
        Update a workout.

        Args:
            workout_id: Workout ID
            **updates: Fields to update (title, activity_type, duration_minutes, start_time, notes)

        Returns:
            Updated Workout instance

        Raises:
            ValueError: If workout not found or invalid field provided
        """
        workout = self.get_workout_by_id(workout_id)
        if not workout:
            raise ValueError(f"Workout with id {workout_id} not found")

        # Valid updatable fields
        allowed_fields = {
            'title', 'activity_type', 'duration_minutes',
            'start_time', 'notes', 'date'
        }

        # Check for invalid fields
        invalid_fields = set(updates.keys()) - allowed_fields
        if invalid_fields:
            raise ValueError(f"Invalid fields: {invalid_fields}. Allowed fields: {allowed_fields}")

        # Flag to track if we need to recalculate calories
        recalculate_calories = False

        # Apply updates
        for key, value in updates.items():
            if key == 'activity_type':
                # Validate activity type
                if not isinstance(value, ActivityTypeEnum):
                    try:
                        value = ActivityTypeEnum(value)
                    except ValueError:
                        valid_types = [e.value for e in ActivityTypeEnum]
                        raise ValueError(f"Invalid activity_type. Must be one of: {valid_types}")
                recalculate_calories = True
            elif key == 'duration_minutes':
                if value <= 0:
                    raise ValueError(f"Duration must be positive, got {value}")
                recalculate_calories = True

            setattr(workout, key, value)

        # Recalculate calories if activity or duration changed
        if recalculate_calories:
            workout.estimated_calories = self.calculate_workout_calories(
                user_id=workout.user_id,
                activity_type=workout.activity_type,
                duration_minutes=workout.duration_minutes
            )

        try:
            self.db.commit()
            self.db.refresh(workout)
            return workout
        except IntegrityError as e:
            self.db.rollback()
            raise ValueError(f"Database integrity error: {str(e)}")

    def delete_workout(self, workout_id: int) -> bool:
        """
        Delete a workout.

        Args:
            workout_id: Workout ID

        Returns:
            True if deleted, False if not found
        """
        workout = self.get_workout_by_id(workout_id)
        if not workout:
            return False

        self.db.delete(workout)
        self.db.commit()
        return True

    def get_total_exercise_calories_for_date(self, user_id: int, date: date) -> float:
        """
        Get total exercise calories for a user on a specific date.

        Useful for daily TDEE calculations.

        Args:
            user_id: User ID
            date: Target date

        Returns:
            Total calories burned from all workouts on that date
        """
        workouts = self.get_workouts_by_date(user_id, date)
        return sum(w.estimated_calories for w in workouts)

    def validate_workout_exists(self, workout_id: int) -> Workout:
        """
        Helper method to validate workout exists and return it.

        Args:
            workout_id: Workout ID

        Returns:
            Workout instance

        Raises:
            ValueError: If workout not found
        """
        workout = self.get_workout_by_id(workout_id)
        if not workout:
            raise ValueError(f"Workout with id {workout_id} not found")
        return workout
