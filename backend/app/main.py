"""
Main FastAPI application for Adaptive Fitness Calculator.

This is the entry point for the backend API.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.config import init_db
from app.api.routes import users, workouts, calculator, metrics

# Create FastAPI app
app = FastAPI(
    title="Adaptive Fitness Calculator API",
    description="Backend API for tracking fitness goals, workouts, and nutrition",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(users.router, prefix="/api/v1")
app.include_router(workouts.router, prefix="/api/v1")
app.include_router(calculator.router, prefix="/api/v1")
app.include_router(metrics.router, prefix="/api/v1")


@app.on_event("startup")
def startup_event():
    """Initialize database on startup."""
    init_db()
    print("🚀 Adaptive Fitness Calculator API is ready!")


@app.get("/")
def root():
    """Root endpoint - API health check."""
    return {
        "message": "Adaptive Fitness Calculator API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
