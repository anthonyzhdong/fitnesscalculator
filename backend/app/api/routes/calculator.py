"""
Calculator API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import date as date_type

from app.database.config import get_db
from app.services.calculator_service import CalculatorService
from app.api.schemas.calculator_schemas import (
    CalculateResponse,
    DailySummaryResponse,
    MacroBreakdown
)
from app.api.schemas.metric_schemas import MetricCreate, MetricResponse

router = APIRouter(prefix="/calculate", tags=["calculator"])


@router.get("/{user_id}/{date}", response_model=CalculateResponse)
def calculate_daily_totals(
    user_id: int,
    date: str,
    custom_protein_percent: float = None,
    custom_fat_percent: float = None,
    custom_carb_percent: float = None,
    db: Session = Depends(get_db)
): 
    """
    Calculate daily TDEE and macros for a user on a specific date.

    This endpoint calculates on-the-fly without saving to database.
    Use POST /metrics to save the result.

    Args:
        user_id: User ID
        date: Date in ISO format (YYYY-MM-DD)
        custom_protein_percent: Optional custom protein percentage
        custom_fat_percent: Optional custom fat percentage
        custom_carb_percent: Optional custom carb percentage
        db: Database session

    Returns:
        Calculated calories and macros

    Raises:
        HTTPException: If user not found or invalid date
    """
    service = CalculatorService(db)

    # Parse date
    try:
        target_date = date_type.fromisoformat(date)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD"
        )

    # Validate custom macros if provided
    custom_macros = None
    if custom_protein_percent is not None or custom_fat_percent is not None or custom_carb_percent is not None:
        if custom_protein_percent is None or custom_fat_percent is None or custom_carb_percent is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="If providing custom macros, all three percentages (protein, fat, carb) must be provided"
            )
        custom_macros = (custom_protein_percent, custom_fat_percent, custom_carb_percent)

    try:
        result = service.calculate_daily_totals(user_id, target_date, custom_macros)

        # Convert to response schema
        response_data = {
            "total_calories": result.total_calories,
            "breakdown": result.breakdown,
            "macros": MacroBreakdown(
                protein_g=result.macros.protein_g,
                fat_g=result.macros.fat_g,
                carbs_g=result.macros.carbs_g
            ) if result.macros else None
        }

        return response_data
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{user_id}/{date}/summary", response_model=DailySummaryResponse)
def get_daily_summary(user_id: int, date: str, db: Session = Depends(get_db)):
    """
    Get comprehensive daily summary including calculations, stored data, and workouts.

    Args:
        user_id: User ID
        date: Date in ISO format (YYYY-MM-DD)
        db: Database session

    Returns:
        Complete daily summary

    Raises:
        HTTPException: If user not found or invalid date
    """
    service = CalculatorService(db)

    # Parse date
    try:
        target_date = date_type.fromisoformat(date)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD"
        )

    try:
        summary = service.get_daily_summary(user_id, target_date)
        return summary
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/metrics", response_model=MetricResponse, status_code=status.HTTP_201_CREATED)
def save_daily_metric(metric_data: MetricCreate, db: Session = Depends(get_db)):
    """
    Calculate and save (or update) a daily metric.

    This endpoint:
    1. Calculates TDEE and macros for the date
    2. Saves or updates the daily metric in the database

    Args:
        metric_data: Metric creation data
        db: Database session

    Returns:
        Created or updated metric

    Raises:
        HTTPException: If user not found or validation fails
    """
    service = CalculatorService(db)

    # Prepare custom macros if provided
    custom_macros = None
    if (metric_data.custom_protein_percent is not None and
        metric_data.custom_fat_percent is not None and
        metric_data.custom_carb_percent is not None):
        custom_macros = (
            metric_data.custom_protein_percent,
            metric_data.custom_fat_percent,
            metric_data.custom_carb_percent
        )

    try:
        metric = service.save_daily_metric(
            user_id=metric_data.user_id,
            target_date=metric_data.date,
            weight_kg=metric_data.weight_kg,
            custom_macros=custom_macros,
            actual_calories_consumed=metric_data.actual_calories_consumed,
            notes=metric_data.notes
        )

        # Convert to dict for response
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


@router.put("/metrics/{user_id}/{date}/recalculate", response_model=MetricResponse)
def recalculate_metric(
    user_id: int,
    date: str,
    custom_protein_percent: float = None,
    custom_fat_percent: float = None,
    custom_carb_percent: float = None,
    db: Session = Depends(get_db)
):
    """
    Recalculate an existing daily metric.

    Useful when:
    - User's profile changes (weight, activity level, goal)
    - Workouts are added/removed/updated
    - You want to apply custom macros

    Args:
        user_id: User ID
        date: Date in ISO format (YYYY-MM-DD)
        custom_protein_percent: Optional custom protein percentage
        custom_fat_percent: Optional custom fat percentage
        custom_carb_percent: Optional custom carb percentage
        db: Database session

    Returns:
        Updated metric

    Raises:
        HTTPException: If metric not found or validation fails
    """
    service = CalculatorService(db)

    # Parse date
    try:
        target_date = date_type.fromisoformat(date)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD"
        )

    # Prepare custom macros if provided
    custom_macros = None
    if custom_protein_percent is not None or custom_fat_percent is not None or custom_carb_percent is not None:
        if custom_protein_percent is None or custom_fat_percent is None or custom_carb_percent is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="If providing custom macros, all three percentages must be provided"
            )
        custom_macros = (custom_protein_percent, custom_fat_percent, custom_carb_percent)

    try:
        metric = service.recalculate_metric(user_id, target_date, custom_macros)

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
