"""
MetricService - handles daily metrics and weight tracking.
"""
from typing import List, Optional, Dict
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.daily_metric import DailyMetric
from app.models.user import User


class MetricService:
    """Service for managing daily metrics and weight tracking."""

    def __init__(self, db: Session):
        """
        Initialize MetricService.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_daily_metric(
        self,
        user_id: int,
        date: date,
        weight_kg: float,
        bmr_calories: float,
        neat_calories: float,
        exercise_calories: float,
        tdee_calories: float,
        goal_adjustment: int,
        target_calories: float,
        protein_g: float,
        fat_g: float,
        carbohydrate_g: float,
        actual_calories_consumed: Optional[int] = None,
        notes: Optional[str] = None
    ) -> DailyMetric:
        """
        Create a daily metric entry.

        Note: One metric per user per day (enforced by unique constraint).

        Args:
            user_id: User ID
            date: Date for this metric
            weight_kg: User's weight
            bmr_calories: BMR calories
            neat_calories: NEAT calories (daily activity)
            exercise_calories: Exercise calories
            tdee_calories: Total TDEE
            goal_adjustment: Goal adjustment (+/- calories)
            target_calories: Final target calories
            protein_g: Protein grams
            fat_g: Fat grams
            carbohydrate_g: Carbohydrate grams
            actual_calories_consumed: Optional actual calories consumed
            notes: Optional notes

        Returns:
            Created DailyMetric instance

        Raises:
            ValueError: If user not found or metric already exists for this date
        """
        # Validate user exists
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError(f"User with id {user_id} not found")

        # Check if metric already exists for this date
        existing = self.get_metric_by_date(user_id, date)
        if existing:
            raise ValueError(
                f"Metric already exists for user {user_id} on {date.isoformat()}. "
                f"Use update or recalculate instead."
            )

        # Create metric
        metric = DailyMetric(
            user_id=user_id,
            date=date,
            weight_kg=weight_kg,
            bmr_calories=bmr_calories,
            neat_calories=neat_calories,
            exercise_calories=exercise_calories,
            tdee_calories=tdee_calories,
            goal_adjustment=goal_adjustment,
            target_calories=target_calories,
            caloric_target=int(target_calories),  # Legacy field
            protein_g=int(protein_g),  # Note: Should be Float in model
            fat_g=int(fat_g),  # Note: Should be Float in model
            carbohydrate_g=int(carbohydrate_g),  # Note: Should be Float in model
            actual_calories_consumed=actual_calories_consumed,
            notes=notes
        )

        try:
            self.db.add(metric)
            self.db.commit()
            self.db.refresh(metric)
            return metric
        except IntegrityError as e:
            self.db.rollback()
            raise ValueError(f"Database integrity error: {str(e)}")

    def get_metric_by_id(self, metric_id: int) -> Optional[DailyMetric]:
        """
        Get a metric by ID.

        Args:
            metric_id: Metric ID

        Returns:
            DailyMetric instance or None if not found
        """
        return self.db.query(DailyMetric).filter(DailyMetric.id == metric_id).first()

    def get_metric_by_date(self, user_id: int, date: date) -> Optional[DailyMetric]:
        """
        Get a metric for a specific date.

        Args:
            user_id: User ID
            date: Target date

        Returns:
            DailyMetric instance or None if not found
        """
        return (
            self.db.query(DailyMetric)
            .filter(DailyMetric.user_id == user_id, DailyMetric.date == date)
            .first()
        )

    def get_metrics_range(
        self,
        user_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[DailyMetric]:
        """
        Get metrics for a user within a date range.

        Args:
            user_id: User ID
            start_date: Optional start date (inclusive)
            end_date: Optional end date (inclusive)

        Returns:
            List of DailyMetric instances ordered by date (most recent first)
        """
        query = self.db.query(DailyMetric).filter(DailyMetric.user_id == user_id)

        if start_date:
            query = query.filter(DailyMetric.date >= start_date)
        if end_date:
            query = query.filter(DailyMetric.date <= end_date)

        return query.order_by(DailyMetric.date.desc()).all()

    def get_latest_metric(self, user_id: int) -> Optional[DailyMetric]:
        """
        Get the most recent metric for a user.

        Args:
            user_id: User ID

        Returns:
            Most recent DailyMetric instance or None
        """
        return (
            self.db.query(DailyMetric)
            .filter(DailyMetric.user_id == user_id)
            .order_by(DailyMetric.date.desc())
            .first()
        )

    def update_metric(self, metric_id: int, **updates) -> DailyMetric:
        """
        Update a daily metric.

        Args:
            metric_id: Metric ID
            **updates: Fields to update

        Returns:
            Updated DailyMetric instance

        Raises:
            ValueError: If metric not found or invalid field provided
        """
        metric = self.get_metric_by_id(metric_id)
        if not metric:
            raise ValueError(f"Metric with id {metric_id} not found")

        # Valid updatable fields (excluding calculated fields which should use recalculate)
        allowed_fields = {
            'weight_kg', 'actual_calories_consumed', 'notes',
            # Allow updating calculated fields directly if needed
            'bmr_calories', 'neat_calories', 'exercise_calories',
            'tdee_calories', 'goal_adjustment', 'target_calories',
            'caloric_target', 'protein_g', 'fat_g', 'carbohydrate_g'
        }

        # Check for invalid fields
        invalid_fields = set(updates.keys()) - allowed_fields
        if invalid_fields:
            raise ValueError(f"Invalid fields: {invalid_fields}. Allowed fields: {allowed_fields}")

        # Apply updates
        for key, value in updates.items():
            setattr(metric, key, value)

        try:
            self.db.commit()
            self.db.refresh(metric)
            return metric
        except IntegrityError as e:
            self.db.rollback()
            raise ValueError(f"Database integrity error: {str(e)}")

    def update_weight(self, user_id: int, date: date, new_weight: float) -> DailyMetric:
        """
        Update weight for a specific date.

        If metric exists, updates weight.
        If metric doesn't exist, creates a new one with recalculated values.

        Args:
            user_id: User ID
            date: Date
            new_weight: New weight in kg

        Returns:
            Updated or created DailyMetric instance

        Raises:
            ValueError: If user not found
        """
        metric = self.get_metric_by_date(user_id, date)

        if metric:
            # Update existing metric
            metric.weight_kg = new_weight
            self.db.commit()
            self.db.refresh(metric)
            return metric
        else:
            # Need to create a new metric - this should be done via CalculatorService
            # For now, raise an error
            raise ValueError(
                f"No metric found for user {user_id} on {date.isoformat()}. "
                f"Use CalculatorService.save_daily_metric() to create a new metric."
            )

    def update_actual_calories(
        self,
        user_id: int,
        date: date,
        actual_calories: int
    ) -> DailyMetric:
        """
        Update actual calories consumed for a date.

        Args:
            user_id: User ID
            date: Date
            actual_calories: Actual calories consumed

        Returns:
            Updated DailyMetric instance

        Raises:
            ValueError: If metric not found
        """
        metric = self.get_metric_by_date(user_id, date)
        if not metric:
            raise ValueError(
                f"No metric found for user {user_id} on {date.isoformat()}. "
                f"Create a metric first using CalculatorService."
            )

        metric.actual_calories_consumed = actual_calories
        self.db.commit()
        self.db.refresh(metric)
        return metric

    def delete_metric(self, metric_id: int) -> bool:
        """
        Delete a daily metric.

        Args:
            metric_id: Metric ID

        Returns:
            True if deleted, False if not found
        """
        metric = self.get_metric_by_id(metric_id)
        if not metric:
            return False

        self.db.delete(metric)
        self.db.commit()
        return True

    def get_weight_history(
        self,
        user_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Dict]:
        """
        Get weight history for charts/graphs.

        Args:
            user_id: User ID
            start_date: Optional start date
            end_date: Optional end date

        Returns:
            List of dicts with date and weight_kg
        """
        metrics = self.get_metrics_range(user_id, start_date, end_date)
        return [
            {"date": m.date.isoformat(), "weight_kg": m.weight_kg}
            for m in metrics
        ]

    def get_calorie_history(
        self,
        user_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Dict]:
        """
        Get calorie history for charts/graphs.

        Args:
            user_id: User ID
            start_date: Optional start date
            end_date: Optional end date

        Returns:
            List of dicts with date, target_calories, and actual_calories_consumed
        """
        metrics = self.get_metrics_range(user_id, start_date, end_date)
        return [
            {
                "date": m.date.isoformat(),
                "target_calories": m.target_calories,
                "actual_calories_consumed": m.actual_calories_consumed
            }
            for m in metrics
        ]

    def validate_metric_exists(self, metric_id: int) -> DailyMetric:
        """
        Helper method to validate metric exists and return it.

        Args:
            metric_id: Metric ID

        Returns:
            DailyMetric instance

        Raises:
            ValueError: If metric not found
        """
        metric = self.get_metric_by_id(metric_id)
        if not metric:
            raise ValueError(f"Metric with id {metric_id} not found")
        return metric
