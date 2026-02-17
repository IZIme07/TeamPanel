from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine
from app import models  # noqa: F401
import json

# Create database tables
Base.metadata.create_all(bind=engine)

# Create FastAPI application
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="TeamPanel API - Project management and team collaboration platform"
)

# Parse CORS origins
cors_origins = settings.CORS_ORIGINS
if isinstance(cors_origins, str):
    try:
        cors_origins = json.loads(cors_origins)
    except:
        cors_origins = [cors_origins]

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "environment": settings.ENVIRONMENT,
        "version": settings.VERSION
    }


@app.get("/")
def root():
    """Root endpoint."""
    return {
        "message": "Welcome to TeamPanel API",
        "docs": "/docs",
        "health": "/health"
    }


# Include API routers
from app.api import auth
from app.api import compensations
from app.api import reports
from app.api import tasks
from app.api import timelogs

app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(compensations.router, prefix=settings.API_PREFIX)
app.include_router(reports.router, prefix=f"{settings.API_PREFIX}")
app.include_router(tasks.router, prefix=f"{settings.API_PREFIX}")
app.include_router(timelogs.router, prefix=f"{settings.API_PREFIX}")
