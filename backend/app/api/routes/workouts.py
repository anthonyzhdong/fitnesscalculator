"""
Workout API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date

from app.database.config import get_db
from app.services.workout_service import WorkoutService
from app.api.schemas.workout_schemas import (
    WorkoutCreate,
    WorkoutUpdate,
    WorkoutResponse
)

router = APIRouter(prefix="/workouts", tags=["workouts"])


@router.post("/", response_model=WorkoutResponse, status_code=status.HTTP_201_CREATED)
def create_workout(workout_data: WorkoutCreate, db: Session = Depends(get_db)):
    """
    Create a new workout.

    Calories are automatically calculated based on activity type and duration.

    Args:
        workout_data: Workout creation data
        db: Database session

    Returns:
        Created workout with estimated calories

    Raises:
        HTTPException: If validation fails or user not found
    """
    service = WorkoutService(db)

    try:
        workout = service.create_workout(
            user_id=workout_data.user_id,
            date=workout_data.date,
            title=workout_data.title,
            activity_type=workout_data.activity_type,
            duration_minutes=workout_data.duration_minutes,
            start_time=workout_data.start_time,
            notes=workout_data.notes
        )
        return workout.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{workout_id}", response_model=WorkoutResponse)
def get_workout(workout_id: int, db: Session = Depends(get_db)):
    """
    Get a workout by ID.

    Args:
        workout_id: Workout ID
        db: Database session

    Returns:
        Workout data

    Raises:
        HTTPException: If workout not found
    """
    service = WorkoutService(db)
    workout = service.get_workout_by_id(workout_id)

    if not workout:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workout with id {workout_id} not found"
        )

    return workout.to_dict()


@router.get("/user/{user_id}/date/{target_date}", response_model=List[WorkoutResponse])
def get_workouts_by_date(user_id: int, target_date: date, db: Session = Depends(get_db)):
    """
    Get all workouts for a user on a specific date.

    Args:
        user_id: User ID
        target_date: Target date
        db: Database session

    Returns:
        List of workouts
    """
    service = WorkoutService(db)
    workouts = service.get_workouts_by_date(user_id, target_date)
    return [w.to_dict() for w in workouts]


@router.get("/user/{user_id}", response_model=List[WorkoutResponse])
def get_user_workouts(
    user_id: int,
    start_date: Optional[date] = Query(None, description="Start date (inclusive)"),
    end_date: Optional[date] = Query(None, description="End date (inclusive)"),
    db: Session = Depends(get_db)
):
    """
    Get workouts for a user within a date range.

    Args:
        user_id: User ID
        start_date: Optional start date
        end_date: Optional end date
        db: Database session

    Returns:
        List of workouts (ordered by most recent first)
    """
    service = WorkoutService(db)
    workouts = service.get_user_workouts(user_id, start_date, end_date)
    return [w.to_dict() for w in workouts]


@router.put("/{workout_id}", response_model=WorkoutResponse)
def update_workout(workout_id: int, workout_data: WorkoutUpdate, db: Session = Depends(get_db)):
    """
    Update a workout.

    If activity_type or duration changes, calories are automatically recalculated.

    Args:
        workout_id: Workout ID
        workout_data: Fields to update
        db: Database session

    Returns:
        Updated workout

    Raises:
        HTTPException: If workout not found or validation fails
    """
    service = WorkoutService(db)

    # Filter out None values
    updates = {k: v for k, v in workout_data.model_dump().items() if v is not None}

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update"
        )

    try:
        workout = service.update_workout(workout_id, **updates)
        return workout.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{workout_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workout(workout_id: int, db: Session = Depends(get_db)):
    """
    Delete a workout.

    Args:
        workout_id: Workout ID
        db: Database session

    Raises:
        HTTPException: If workout not found
    """
    service = WorkoutService(db)

    deleted = service.delete_workout(workout_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workout with id {workout_id} not found"
        )
