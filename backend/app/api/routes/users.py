"""
User API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict

from app.database.config import get_db
from app.services.user_service import UserService
from app.api.schemas.user_schemas import (
    UserCreate,
    UserUpdate,
    MacroUpdate,
    WeightUpdate,
    UserResponse
)

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Create a new user.

    Args:
        user_data: User creation data
        db: Database session

    Returns:
        Created user

    Raises:
        HTTPException: If validation fails or email already exists
    """
    service = UserService(db)

    try:
        user = service.create_user(
            email=user_data.email,
            age=user_data.age,
            sex=user_data.sex,
            height_cm=user_data.height_cm,
            current_weight=user_data.current_weight,
            activity_level=user_data.activity_level,
            goal=user_data.goal,
            protein_percent=user_data.protein_percent,
            fat_percent=user_data.fat_percent,
            carbohydrate_percent=user_data.carbohydrate_percent,
            target_rate=user_data.target_rate
        )
        return user
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    """
    Get a user by ID.

    Args:
        user_id: User ID
        db: Database session

    Returns:
        User data

    Raises:
        HTTPException: If user not found
    """
    service = UserService(db)
    user = service.get_user_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found"
        )

    return user


@router.get("/email/{email}", response_model=UserResponse)
def get_user_by_email(email: str, db: Session = Depends(get_db)):
    """
    Get a user by email.

    Args:
        email: User email
        db: Database session

    Returns:
        User data

    Raises:
        HTTPException: If user not found
    """
    service = UserService(db)
    user = service.get_user_by_email(email)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with email {email} not found"
        )

    return user


@router.put("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, user_data: UserUpdate, db: Session = Depends(get_db)):
    """
    Update a user.

    Args:
        user_id: User ID
        user_data: Fields to update
        db: Database session

    Returns:
        Updated user

    Raises:
        HTTPException: If user not found or validation fails
    """
    service = UserService(db)

    # Filter out None values
    updates = {k: v for k, v in user_data.model_dump().items() if v is not None}

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update"
        )

    try:
        user = service.update_user(user_id, **updates)
        return user
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.put("/{user_id}/macros", response_model=UserResponse)
def update_macros(user_id: int, macro_data: MacroUpdate, db: Session = Depends(get_db)):
    """
    Update user's macro percentages.

    Args:
        user_id: User ID
        macro_data: Macro percentages
        db: Database session

    Returns:
        Updated user

    Raises:
        HTTPException: If user not found or validation fails
    """
    service = UserService(db)

    try:
        user = service.update_macros(
            user_id=user_id,
            protein_percent=macro_data.protein_percent,
            fat_percent=macro_data.fat_percent,
            carbohydrate_percent=macro_data.carbohydrate_percent
        )
        return user
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.put("/{user_id}/weight", response_model=UserResponse)
def update_weight(user_id: int, weight_data: WeightUpdate, db: Session = Depends(get_db)):
    """
    Update user's current weight.

    Args:
        user_id: User ID
        weight_data: New weight
        db: Database session

    Returns:
        Updated user

    Raises:
        HTTPException: If user not found
    """
    service = UserService(db)

    try:
        user = service.update_weight(user_id, weight_data.new_weight)
        return user
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    """
    Delete a user.

    Args:
        user_id: User ID
        db: Database session

    Raises:
        HTTPException: If user not found
    """
    service = UserService(db)

    deleted = service.delete_user(user_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found"
        )
