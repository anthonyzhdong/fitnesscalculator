"""
UserService - Handles all user-related business logic.

This service manages user profiles including:
- Creating and updating user accounts
- Validating macro percentages
- Retrieving user data
"""

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import Optional, Dict, Any

from app.models.user import User, SexEnum, ActivityLevelEnum, GoalEnum


class UserService:
    """Service for managing user profiles and settings."""

    def __init__(self, db: Session):
        """
        Initialize UserService with database session.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_user(
        self,
        email: str,
        age: int,
        sex: str,
        height_cm: float,
        current_weight: float,
        activity_level: str,
        goal: str,
        protein_percent: float = 25.0,
        fat_percent: float = 30.0,
        carbohydrate_percent: float = 45.0,
        target_rate: float = 0.0
    ) -> User:
        """
        Create a new user profile.

        Args:
            email: Unique email address
            age: User age in years (10-120)
            sex: 'male' or 'female'
            height_cm: Height in centimeters (100-250)
            current_weight: Weight in kilograms (30-300)
            activity_level: Activity level enum value
            goal: Goal enum value
            protein_percent: Protein percentage (default: 25%)
            fat_percent: Fat percentage (default: 30%)
            carbohydrate_percent: Carbohydrate percentage (default: 45%)
            target_rate: Target weight change rate in kg/week

        Returns:
            Created User object

        Raises:
            ValueError: If validation fails (email exists, invalid macros, etc.)
        """
        # Check if email already exists
        existing_user = self.get_user_by_email(email)
        if existing_user:
            raise ValueError(f"User with email {email} already exists")

        # Validate enum values
        try:
            sex_enum = SexEnum(sex.lower())
            activity_enum = ActivityLevelEnum(activity_level.lower())
            goal_enum = GoalEnum(goal.lower())
        except ValueError as e:
            raise ValueError(f"Invalid enum value: {e}")

        # Create user object
        user = User(
            email=email,
            age=age,
            sex=sex_enum,
            height_cm=height_cm,
            current_weight=current_weight,
            activity_level=activity_enum,
            goal=goal_enum,
            protein_percent=protein_percent,
            fat_percent=fat_percent,
            carbohydrate_percent=carbohydrate_percent,
            target_rate=target_rate
        )

        # Validate macro percentages
        try:
            user.validate_macro_percentages()
        except ValueError as e:
            raise ValueError(f"Macro validation failed: {e}")

        # Save to database
        try:
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
            return user
        except IntegrityError as e:
            self.db.rollback()
            raise ValueError(f"Database error: {e}")

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """
        Retrieve user by ID.

        Args:
            user_id: User ID

        Returns:
            User object if found, None otherwise
        """
        return self.db.query(User).filter(User.id == user_id).first()

    def get_user_by_email(self, email: str) -> Optional[User]:
        """
        Retrieve user by email address.

        Args:
            email: User email

        Returns:
            User object if found, None otherwise
        """
        return self.db.query(User).filter(User.email == email).first()

    def update_user(
        self,
        user_id: int,
        **updates: Dict[str, Any]
    ) -> User:
        """
        Update user profile.

        Args:
            user_id: User ID
            **updates: Dictionary of fields to update

        Returns:
            Updated User object

        Raises:
            ValueError: If user not found or validation fails
        """
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError(f"User with ID {user_id} not found")

        # Convert enum string values to enum objects if needed
        if 'sex' in updates and isinstance(updates['sex'], str):
            updates['sex'] = SexEnum(updates['sex'].lower())

        if 'activity_level' in updates and isinstance(updates['activity_level'], str):
            updates['activity_level'] = ActivityLevelEnum(updates['activity_level'].lower())

        if 'goal' in updates and isinstance(updates['goal'], str):
            updates['goal'] = GoalEnum(updates['goal'].lower())

        # Update fields
        for key, value in updates.items():
            if hasattr(user, key):
                setattr(user, key, value)

        # Validate macros if any macro field was updated
        macro_fields = {'protein_percent', 'fat_percent', 'carbohydrate_percent'}
        if any(field in updates for field in macro_fields):
            try:
                user.validate_macro_percentages()
            except ValueError as e:
                self.db.rollback()
                raise ValueError(f"Macro validation failed: {e}")

        # Save changes
        try:
            self.db.commit()
            self.db.refresh(user)
            return user
        except IntegrityError as e:
            self.db.rollback()
            raise ValueError(f"Database error: {e}")

    def update_macros(
        self,
        user_id: int,
        protein_percent: float,
        fat_percent: float,
        carbohydrate_percent: float
    ) -> User:
        """
        Update user's macro preferences with validation.

        Args:
            user_id: User ID
            protein_percent: Protein percentage
            fat_percent: Fat percentage
            carbohydrate_percent: Carbohydrate percentage

        Returns:
            Updated User object

        Raises:
            ValueError: If validation fails
        """
        return self.update_user(
            user_id,
            protein_percent=protein_percent,
            fat_percent=fat_percent,
            carbohydrate_percent=carbohydrate_percent
        )

    def update_weight(self, user_id: int, new_weight: float) -> User:
        """
        Update user's current weight.

        Args:
            user_id: User ID
            new_weight: New weight in kg

        Returns:
            Updated User object

        Raises:
            ValueError: If user not found or weight invalid
        """
        if not 30 <= new_weight <= 300:
            raise ValueError(f"Weight must be between 30-300 kg, got {new_weight}")

        return self.update_user(user_id, current_weight=new_weight)

    def delete_user(self, user_id: int) -> bool:
        """
        Delete a user (use with caution).

        Args:
            user_id: User ID

        Returns:
            True if deleted, False if user not found
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return False

        self.db.delete(user)
        self.db.commit()
        return True

    def get_user_dict(self, user_id: int) -> Optional[Dict[str, Any]]:
        """
        Get user data as dictionary (for API responses).

        Args:
            user_id: User ID

        Returns:
            User data as dictionary, or None if not found
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return None

        return user.to_dict()

    def validate_user_exists(self, user_id: int) -> User:
        """
        Validate that user exists and return it.

        Helper method for other services that need to verify user existence.

        Args:
            user_id: User ID

        Returns:
            User object

        Raises:
            ValueError: If user not found
        """
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError(f"User with ID {user_id} not found")
        return user
