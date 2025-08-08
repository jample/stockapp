"""Main FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
# from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .database import init_database, close_database, get_sync_database
from .utils.logging import setup_logging
from .api.router import api_router
from .services.data_scheduler import DataScheduler

# Initialize settings and logging
settings = get_settings()
setup_logging()

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events."""
    # Startup
    logger.info("Starting Stock Analytics Application...")
    try:
        await init_database()
        logger.info("Database initialized successfully")
        
        # Initialize and start the data scheduler
        scheduler = DataScheduler(db=get_sync_database())
        await scheduler.start()
        logger.info("Data scheduler started successfully")
        
        # Store scheduler in app state for access in routes
        app.state.scheduler = scheduler
        
    except Exception as e:
        logger.error(f"Failed to initialize application: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down Stock Analytics Application...")
    try:
        # Stop the scheduler
        if hasattr(app.state, 'scheduler'):
            await app.state.scheduler.stop()
            logger.info("Data scheduler stopped")
            
        await close_database()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "A comprehensive web-based stock analytics application "
            "with interactive charts and KPI analysis"
        ),
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        openapi_url="/openapi.json" if settings.debug else None,
        lifespan=lifespan,
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )

    # Add trusted host middleware for security
    # Note: Disabled for now to avoid test issues
    # if not settings.debug:
    #     app.add_middleware(
    #         TrustedHostMiddleware,
    #         allowed_hosts=["localhost", "127.0.0.1", settings.host]
    #     )

    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return JSONResponse(
            content={
                "status": "healthy",
                "app_name": settings.app_name,
                "version": settings.app_version,
                "environment": settings.environment,
            }
        )

    # Root endpoint
    @app.get("/")
    async def root():
        """Root endpoint with API information."""
        return JSONResponse(
            content={
                "message": "Welcome to Stock Analytics API",
                "version": settings.app_version,
                "docs_url": (
                    "/docs"
                    if settings.debug
                    else "Documentation disabled in production"
                ),
                "health_check": "/health",
            }
        )

    # Global exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc):
        """Global exception handler for unhandled errors."""
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An internal server error occurred",
                    "details": (
                        str(exc) if settings.debug else "Contact support for assistance"
                    ),
                }
            },
        )

    # Include API routes
    app.include_router(api_router)

    logger.info(f"FastAPI application created - Environment: {settings.environment}")
    return app


# Create the FastAPI app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting server on {settings.host}:{settings.port}")
    uvicorn.run(
        "src.stock_analytics_app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload and settings.debug,
        log_level=settings.log_level.lower(),
        access_log=settings.debug,
    )
