"""
Metric API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date

from app.database.config import get_db
from app.services.metric_service import MetricService
from app.api.schemas.metric_schemas import (
    MetricUpdate,
    ActualCaloriesUpdate,
    MetricResponse,
    WeightHistoryPoint,
    CalorieHistoryPoint
)

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/{metric_id}", response_model=MetricResponse)
def get_metric(metric_id: int, db: Session = Depends(get_db)):
    """
    Get a metric by ID.

    Args:
        metric_id: Metric ID
        db: Database session

    Returns:
        Metric data

    Raises:
        HTTPException: If metric not found
    """
    service = MetricService(db)
    metric = service.get_metric_by_id(metric_id)

    if not metric:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Metric with id {metric_id} not found"
        )

    return {
        "id": metric.id,
        "user_id": metric.user_id,
        "date": metric.date.isoformat(),
        "weight_kg": metric.weight_kg,
        "bmr_calories": metric.bmr_calories,
        "neat_calories": metric.neat_calories,
        "exercise_calories": metric.exercise_calories,
        "tdee_calories": metric.tdee_calories,
        "goal_adjustment": metric.goal_adjustment,
        "target_calories": metric.target_calories,
        "protein_g": metric.protein_g,
        "fat_g": metric.fat_g,
        "carbohydrate_g": metric.carbohydrate_g,
        "actual_calories_consumed": metric.actual_calories_consumed,
        "notes": metric.notes
    }


@router.get("/user/{user_id}/date/{target_date}", response_model=MetricResponse)
def get_metric_by_date(user_id: int, target_date: date, db: Session = Depends(get_db)):
    """
    Get a metric for a specific date.

    Args:
        user_id: User ID
        target_date: Target date
        db: Database session

    Returns:
        Metric data

    Raises:
        HTTPException: If metric not found
    """
    service = MetricService(db)
    metric = service.get_metric_by_date(user_id, target_date)

    if not metric:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No metric found for user {user_id} on {target_date.isoformat()}"
        )

    return {
        "id": metric.id,
        "user_id": metric.user_id,
        "date": metric.date.isoformat(),
        "weight_kg": metric.weight_kg,
        "bmr_calories": metric.bmr_calories,
        "neat_calories": metric.neat_calories,
        "exercise_calories": metric.exercise_calories,
        "tdee_calories": metric.tdee_calories,
        "goal_adjustment": metric.goal_adjustment,
        "target_calories": metric.target_calories,
        "protein_g": metric.protein_g,
        "fat_g": metric.fat_g,
        "carbohydrate_g": metric.carbohydrate_g,
        "actual_calories_consumed": metric.actual_calories_consumed,
        "notes": metric.notes
    }


@router.get("/user/{user_id}/latest", response_model=MetricResponse)
def get_latest_metric(user_id: int, db: Session = Depends(get_db)):
    """
    Get the most recent metric for a user.

    Args:
        user_id: User ID
        db: Database session

    Returns:
        Latest metric data

    Raises:
        HTTPException: If no metrics found
    """
    service = MetricService(db)
    metric = service.get_latest_metric(user_id)

    if not metric:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No metrics found for user {user_id}"
        )

    return {
        "id": metric.id,
        "user_id": metric.user_id,
        "date": metric.date.isoformat(),
        "weight_kg": metric.weight_kg,
        "bmr_calories": metric.bmr_calories,
        "neat_calories": metric.neat_calories,
        "exercise_calories": metric.exercise_calories,
        "tdee_calories": metric.tdee_calories,
        "goal_adjustment": metric.goal_adjustment,
        "target_calories": metric.target_calories,
        "protein_g": metric.protein_g,
        "fat_g": metric.fat_g,
        "carbohydrate_g": metric.carbohydrate_g,
        "actual_calories_consumed": metric.actual_calories_consumed,
        "notes": metric.notes
    }


@router.get("/user/{user_id}", response_model=List[MetricResponse])
def get_metrics_range(
    user_id: int,
    start_date: Optional[date] = Query(None, description="Start date (inclusive)"),
    end_date: Optional[date] = Query(None, description="End date (inclusive)"),
    db: Session = Depends(get_db)
):
    """
    Get metrics for a user within a date range.

    Args:
        user_id: User ID
        start_date: Optional start date
        end_date: Optional end date
        db: Database session

    Returns:
        List of metrics (ordered by most recent first)
    """
    service = MetricService(db)
    metrics = service.get_metrics_range(user_id, start_date, end_date)

    return [
        {
            "id": m.id,
            "user_id": m.user_id,
            "date": m.date.isoformat(),
            "weight_kg": m.weight_kg,
            "bmr_calories": m.bmr_calories,
            "neat_calories": m.neat_calories,
            "exercise_calories": m.exercise_calories,
            "tdee_calories": m.tdee_calories,
            "goal_adjustment": m.goal_adjustment,
            "target_calories": m.target_calories,
            "protein_g": m.protein_g,
            "fat_g": m.fat_g,
            "carbohydrate_g": m.carbohydrate_g,
            "actual_calories_consumed": m.actual_calories_consumed,
            "notes": m.notes
        }
        for m in metrics
    ]


@router.put("/{metric_id}", response_model=MetricResponse)
def update_metric(metric_id: int, metric_data: MetricUpdate, db: Session = Depends(get_db)):
    """
    Update a metric.

    Note: This updates the stored values directly. To recalculate based on
    current profile/workouts, use PUT /calculate/metrics/{user_id}/{date}/recalculate

    Args:
        metric_id: Metric ID
        metric_data: Fields to update
        db: Database session

    Returns:
        Updated metric

    Raises:
        HTTPException: If metric not found or validation fails
    """
    service = MetricService(db)

    # Filter out None values
    updates = {k: v for k, v in metric_data.model_dump().items() if v is not None}

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update"
        )

    try:
        metric = service.update_metric(metric_id, **updates)

        return {
            "id": metric.id,
            "user_id": metric.user_id,
            "date": metric.date.isoformat(),
            "weight_kg": metric.weight_kg,
            "bmr_calories": metric.bmr_calories,
            "neat_calories": metric.neat_calories,
            "exercise_calories": metric.exercise_calories,
            "tdee_calories": metric.tdee_calories,
            "goal_adjustment": metric.goal_adjustment,
            "target_calories": metric.target_calories,
            "protein_g": metric.protein_g,
            "fat_g": metric.fat_g,
            "carbohydrate_g": metric.carbohydrate_g,
            "actual_calories_consumed": metric.actual_calories_consumed,
            "notes": metric.notes
        }
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.put("/user/{user_id}/date/{target_date}/calories", response_model=MetricResponse)
def update_actual_calories(
    user_id: int,
    target_date: date,
    calories_data: ActualCaloriesUpdate,
    db: Session = Depends(get_db)
):
    """
    Update actual calories consumed for a specific date.

    Args:
        user_id: User ID
        target_date: Target date
        calories_data: Actual calories consumed
        db: Database session

    Returns:
        Updated metric

    Raises:
        HTTPException: If metric not found
    """
    service = MetricService(db)

    try:
        metric = service.update_actual_calories(
            user_id,
            target_date,
            calories_data.actual_calories
        )

        return {
            "id": metric.id,
            "user_id": metric.user_id,
            "date": metric.date.isoformat(),
            "weight_kg": metric.weight_kg,
            "bmr_calories": metric.bmr_calories,
            "neat_calories": metric.neat_calories,
            "exercise_calories": metric.exercise_calories,
            "tdee_calories": metric.tdee_calories,
            "goal_adjustment": metric.goal_adjustment,
            "target_calories": metric.target_calories,
            "protein_g": metric.protein_g,
            "fat_g": metric.fat_g,
            "carbohydrate_g": metric.carbohydrate_g,
            "actual_calories_consumed": metric.actual_calories_consumed,
            "notes": metric.notes
        }
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{metric_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_metric(metric_id: int, db: Session = Depends(get_db)):
    """
    Delete a metric.

    Args:
        metric_id: Metric ID
        db: Database session

    Raises:
        HTTPException: If metric not found
    """
    service = MetricService(db)

    deleted = service.delete_metric(metric_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Metric with id {metric_id} not found"
        )


@router.get("/user/{user_id}/weight-history", response_model=List[WeightHistoryPoint])
def get_weight_history(
    user_id: int,
    start_date: Optional[date] = Query(None, description="Start date (inclusive)"),
    end_date: Optional[date] = Query(None, description="End date (inclusive)"),
    db: Session = Depends(get_db)
):
    """
    Get weight history for charts/graphs.

    Args:
        user_id: User ID
        start_date: Optional start date
        end_date: Optional end date
        db: Database session

    Returns:
        List of weight data points
    """
    service = MetricService(db)
    history = service.get_weight_history(user_id, start_date, end_date)
    return history


@router.get("/user/{user_id}/calorie-history", response_model=List[CalorieHistoryPoint])
def get_calorie_history(
    user_id: int,
    start_date: Optional[date] = Query(None, description="Start date (inclusive)"),
    end_date: Optional[date] = Query(None, description="End date (inclusive)"),
    db: Session = Depends(get_db)
):
    """
    Get calorie history for charts/graphs.

    Args:
        user_id: User ID
        start_date: Optional start date
        end_date: Optional end date
        db: Database session

    Returns:
        List of calorie data points (target vs actual)
    """
    service = MetricService(db)
    history = service.get_calorie_history(user_id, start_date, end_date)
    return history
