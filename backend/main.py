from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import models
from database import engine
from routers import users, categories, transactions


# CREATE ALL TABLES IN MYSQL
models.Base.metadata.create_all(bind=engine)


# APP INSTANCE
app = FastAPI(
    title="Smart Expense Tracker API",
    description="AI-powered personal finance tracker with auto expense categorization",
    version="1.0.0"
)


# CORS MIDDLEWARE
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# REGISTER ALL ROUTERS
app.include_router(users.router)
app.include_router(categories.router)
app.include_router(transactions.router)


# ROOT ENDPOINT
@app.get("/", tags=["Health"])
def root():
    return {
        "message": "Smart Expense Tracker API is running",
        "docs": "/docs",
        "version": "1.0.0"
    }


# HEALTH CHECK
@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
    }