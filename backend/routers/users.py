from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from database import get_db
from models import User, Category
from schemas import UserCreate, UserResponse, Token
from auth import hash_password, authenticate_user, create_access_token, get_current_user

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

DEFAULT_CATEGORIES = [
    "Food & Dining", "Groceries", "Transportation", "Fuel",
    "Shopping", "Entertainment", "Health & Medical", "Gym & Fitness",
    "Education", "Utilities", "Rent", "Travel", "Personal Care",
    "Subscriptions", "Electronics", "Gifts & Donations", "Investment",
    "Miscellaneous",
]


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    existing_email = db.query(User).filter(User.email == user_data.email).first()
    if existing_email:
        raise HTTPException(status_code=400, detail="this email is already registered")

    existing_username = db.query(User).filter(User.username == user_data.username).first()
    if existing_username:
        raise HTTPException(status_code=400, detail="this username is already taken")

    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hash_password(user_data.password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    for cat_name in DEFAULT_CATEGORIES:
        category = Category(name=cat_name, user_id=new_user.id)
        db.add(category)
    db.commit()

    return new_user


# ── LOGIN — now accepts form data so Swagger Authorize works ──
@router.post("/login", response_model=Token)
def login(
    credentials: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    # Swagger sends email in the username field
    user = authenticate_user(db, credentials.username, credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="wrong email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(data={"sub": user.email})
    return {
        "access_token": token,
        "token_type": "bearer"
    }


@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user