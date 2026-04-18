from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import User, Category
from schemas import UserCreate, UserResponse, LoginRequest, Token
from auth import hash_password, authenticate_user, create_access_token, get_current_user

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

# these are the default categories every new user gets
DEFAULT_CATEGORIES = [
    "Food & Dining",
    "Groceries",
    "Transportation",
    "Fuel",
    "Shopping",
    "Entertainment",
    "Health & Medical",
    "Gym & Fitness",
    "Education",
    "Utilities",
    "Rent",
    "Travel",
    "Personal Care",
    "Subscriptions",
    "Electronics",
    "Gifts & Donations",
    "Investment",
    "Miscellaneous",
]


# REGISTER
@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):

    # check if email already taken
    existing_email = db.query(User).filter(User.email == user_data.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="this email is already registered"
        )

    # check if username already taken
    existing_username = db.query(User).filter(User.username == user_data.username).first()
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="this username is already taken"
        )

    # never store plain passwords — always hash first
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hash_password(user_data.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # seed the 15+ default categories for this user
    # so their account feels ready to use right away
    for cat_name in DEFAULT_CATEGORIES:
        category = Category(name=cat_name, user_id=new_user.id)
        db.add(category)

    db.commit()

    return new_user


#login
@router.post("/login", response_model=Token)
def login(credentials: LoginRequest, db: Session = Depends(get_db)):

    # check email + password together
    user = authenticate_user(db, credentials.email, credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="wrong email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # generate JWT token with user email inside
    token = create_access_token(data={"sub": user.email})

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# GET CURRENT USER PROFILE
@router.get("/me", response_model=UserResponse)
def get_my_profile(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # current_user is automatically injected by get_current_user
    # no need to query DB again — we already have the user
    return current_user