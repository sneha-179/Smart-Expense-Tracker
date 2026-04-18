from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from database import get_db
from models import User
from schemas import TokenData
import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY                = os.getenv("SECRET_KEY")
ALGORITHM                 = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# PASSWORD FUNCTIONS
def hash_password(password: str) -> str:
    """Converts plain password → hashed password for storing in DB"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Checks if entered password matches the stored hashed password"""
    return pwd_context.verify(plain_password, hashed_password)


#JWT TOKEN FUNCTIONS
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Creates a JWT token with user data inside
    Token expires after ACCESS_TOKEN_EXPIRE_MINUTES (default 30 mins)
    """
    to_encode = data.copy()

    # set expiry time
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})

    # encode the token with SECRET_KEY
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> Optional[str]:
    """
    Decodes a JWT token and returns the email inside it
    Returns None if token is invalid or expired
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")   # "sub" is where we store email
        if email is None:
            return None
        return email
    except JWTError:
        return None


# FASTAPI DEPENDENCY TO GET CURRENT USER
def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    FastAPI dependency used in every protected route
    Extracts user from JWT token automatically
    Raises 401 if token is missing, invalid or expired
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    #decode token to get email
    email = verify_token(token)
    if email is None:
        raise credentials_exception

    # fetch user from DB using email
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception

    return user   #this user object will be available in the route as "current_user"

#authentication function to check email and password during login
def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    """
    Checks if user exists and password is correct
    Returns User object if valid, None if invalid
    """
    # find user by email
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return None

    # check password
    if not verify_password(password, user.hashed_password):
        return None

    return user