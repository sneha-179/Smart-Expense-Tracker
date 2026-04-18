from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class UserCreate(BaseModel):
    """Used when registering a new user"""
    username: str
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    """What we send back after creating/fetching a user"""
    id: int
    username: str
    email: str
    created_at: datetime

    class Config:
        orm_mode = True   # allows SQLAlchemy model → Pydantic conversion



class LoginRequest(BaseModel):
    """Used when user logs in"""
    email: str
    password: str

class Token(BaseModel):
    """JWT token response after login"""
    access_token: str
    token_type: str

class TokenData(BaseModel):
    """Data extracted from inside the JWT token"""
    email: Optional[str] = None



class CategoryCreate(BaseModel):
    """Used when creating a new category"""
    name: str

class CategoryResponse(BaseModel):
    """What we send back for a category"""
    id: int
    name: str
    user_id: int
    created_at: datetime

    class Config:
        orm_mode = True


class TransactionCreate(BaseModel):
    """Used when creating a new transaction"""
    title: str
    amount: float
    description: Optional[str] = None
    category_id: Optional[int] = None   # optional — AI will auto-assign if not given

class TransactionUpdate(BaseModel):
    """Used when updating an existing transaction — all fields optional"""
    title: Optional[str] = None
    amount: Optional[float] = None
    description: Optional[str] = None
    category_id: Optional[int] = None

class TransactionResponse(BaseModel):
    """What we send back for a transaction"""
    id: int
    title: str
    amount: float
    description: Optional[str] = None
    category_id: Optional[int] = None
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        orm_mode = True