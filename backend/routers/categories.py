from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from models import Category, Transaction
from schemas import CategoryCreate, CategoryResponse
from auth import get_current_user
from models import User

router = APIRouter(
    prefix="/categories",
    tags=["Categories"]
)


# GET ALL CATEGORIES
@router.get("/", response_model=List[CategoryResponse])
def get_all_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # only fetch categories that belong to this user
    # this is the multi-tenant isolation in action
    categories = db.query(Category).filter(
        Category.user_id == current_user.id
    ).all()

    return categories


# GET SINGLE CATEGORY
@router.get("/{category_id}", response_model=CategoryResponse)
def get_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    category = db.query(Category).filter(
        Category.id == category_id,
        Category.user_id == current_user.id   # ← cant access other users categories
    ).first()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="category not found or doesn't belong to you"
        )

    return category


# CREATE CATEGORY
@router.post("/", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    category_data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # don't allow duplicate category names for same user
    existing = db.query(Category).filter(
        Category.name == category_data.name,
        Category.user_id == current_user.id
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="you already have a category with this name"
        )

    new_category = Category(
        name=category_data.name,
        user_id=current_user.id
    )

    db.add(new_category)
    db.commit()
    db.refresh(new_category)

    return new_category


# UPDATE CATEGORY
@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    category_data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    category = db.query(Category).filter(
        Category.id == category_id,
        Category.user_id == current_user.id
    ).first()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="category not found or doesn't belong to you"
        )

    # check new name doesn't clash with existing ones
    name_clash = db.query(Category).filter(
        Category.name == category_data.name,
        Category.user_id == current_user.id,
        Category.id != category_id           # exclude current category from check
    ).first()

    if name_clash:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="another category with this name already exists"
        )

    category.name = category_data.name
    db.commit()
    db.refresh(category)

    return category


# DELETE CATEGORY
@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    category = db.query(Category).filter(
        Category.id == category_id,
        Category.user_id == current_user.id
    ).first()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="category not found or doesn't belong to you"
        )

    # check if any transactions are using this category
    # don't delete if it's still in use
    linked_transactions = db.query(Transaction).filter(
        Transaction.category_id == category_id
    ).count()

    if linked_transactions > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"cannot delete — {linked_transactions} transaction(s) are still using this category"
        )

    db.delete(category)
    db.commit()

    return None