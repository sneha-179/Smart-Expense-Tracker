from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from database import get_db
from models import Transaction, Category, User
from schemas import TransactionCreate, TransactionUpdate, TransactionResponse
from auth import get_current_user
from ai_categorizer import categorize_expense

router = APIRouter(
    prefix="/transactions",
    tags=["Transactions"]
)

# helper function to validate category ownership
def _validate_category(category_id: int, user_id: int, db: Session) -> Category:
    category = db.query(Category).filter(
        Category.id == category_id,
        Category.user_id == user_id
    ).first()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="category not found or doesn't belong to you"
        )
    return category


# CREATE TRANSACTION
@router.post("/", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
def create_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    category_id = data.category_id

    # if user didn't pick a category — let AI decide
    if not category_id:
        ai_category_name = categorize_expense(
            title=data.title,
            description=data.description or "",
            amount=data.amount
        )

        # find the matching category in DB for this user
        matched_category = db.query(Category).filter(
            Category.name == ai_category_name,
            Category.user_id == current_user.id
        ).first()

        # if AI returned something valid and it exists in DB — use it
        if matched_category:
            category_id = matched_category.id
            print(f"[AI] auto-categorized '{data.title}' → '{ai_category_name}'")
        else:
            # fallback to Miscellaneous if nothing matched
            misc = db.query(Category).filter(
                Category.name == "Miscellaneous",
                Category.user_id == current_user.id
            ).first()
            category_id = misc.id if misc else None

    else:
        # user manually picked a category — just validate it
        _validate_category(category_id, current_user.id, db)

    new_transaction = Transaction(
        title=data.title,
        amount=data.amount,
        description=data.description,
        category_id=category_id,
        user_id=current_user.id
    )

    db.add(new_transaction)
    db.commit()
    db.refresh(new_transaction)

    return new_transaction


# GET ALL TRANSACTIONS
@router.get("/", response_model=List[TransactionResponse])
def get_all_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    category_id: Optional[int] = Query(None, description="filter by category"),
    min_amount: Optional[float] = Query(None, description="minimum amount"),
    max_amount: Optional[float] = Query(None, description="maximum amount"),
    limit: int = Query(50, le=200, description="max results to return"),
    offset: int = Query(0, description="how many to skip — for pagination")
):
    # start with base query — only this user's transactions
    query = db.query(Transaction).filter(
        Transaction.user_id == current_user.id
    )

    # apply optional filters if provided
    if category_id:
        query = query.filter(Transaction.category_id == category_id)

    if min_amount is not None:
        query = query.filter(Transaction.amount >= min_amount)

    if max_amount is not None:
        query = query.filter(Transaction.amount <= max_amount)

    # newest first, with pagination support
    transactions = query.order_by(
        Transaction.created_at.desc()
    ).offset(offset).limit(limit).all()

    return transactions


# GET SINGLE TRANSACTION
@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    transaction = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.user_id == current_user.id
    ).first()

    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="transaction not found or doesn't belong to you"
        )

    return transaction



# UPDATE TRANSACTION
@router.put("/{transaction_id}", response_model=TransactionResponse)
def update_transaction(
    transaction_id: int,
    data: TransactionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    transaction = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.user_id == current_user.id
    ).first()

    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="transaction not found or doesn't belong to you"
        )

    # only update fields that were actually sent
    # skip fields that are None
    if data.title is not None:
        transaction.title = data.title

    if data.amount is not None:
        transaction.amount = data.amount

    if data.description is not None:
        transaction.description = data.description

    if data.category_id is not None:
        _validate_category(data.category_id, current_user.id, db)
        transaction.category_id = data.category_id

    db.commit()
    db.refresh(transaction)

    return transaction


# DELETE TRANSACTION
@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    transaction = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.user_id == current_user.id
    ).first()

    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="transaction not found or doesn't belong to you"
        )

    db.delete(transaction)
    db.commit()

    return None


# GET SPENDING SUMMARY
@router.get("/summary/by-category")
def get_spending_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # grab all transactions for this user with their category names
    transactions = db.query(Transaction).filter(
        Transaction.user_id == current_user.id
    ).all()

    if not transactions:
        return {"message": "no transactions yet", "summary": []}

    # group and sum by category manually
    # simple and readable — no complex SQL needed here
    summary = {}
    for t in transactions:
        cat_name = t.category.name if t.category else "Uncategorized"
        if cat_name not in summary:
            summary[cat_name] = {"category": cat_name, "total": 0, "count": 0}
        summary[cat_name]["total"] += t.amount
        summary[cat_name]["count"] += 1

    # sort by highest spending first
    sorted_summary = sorted(
        summary.values(),
        key=lambda x: x["total"],
        reverse=True
    )

    total_spent = sum(t.amount for t in transactions)

    return {
        "total_spent": round(total_spent, 2),
        "total_transactions": len(transactions),
        "summary": sorted_summary
    }