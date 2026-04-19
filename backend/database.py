from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    pool_size=20,          # maintain 20 connections
    max_overflow=30,       # allow 30 extra under load
    pool_timeout=30,       # wait 30s before giving up
    pool_recycle=1800,     # recycle connections every 30 mins
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db        # gives db session to the route
    finally:
        db.close()      # always closes after request is done
