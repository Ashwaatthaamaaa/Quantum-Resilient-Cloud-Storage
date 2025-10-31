"""
Main FastAPI application for Quantum-Resilient Cloud Storage
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes import keys_router, files_router, ui_router
from app.storage import MinIOClient

# Configure logging
logging.basicConfig(
    level=logging.INFO if settings.DEBUG else logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle manager for FastAPI application
    Handles startup and shutdown events
    """
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    
    # Ensure directories exist
    settings.ensure_directories()
    logger.info("Ensured required directories exist")
    
    # Initialize MinIO connection
    try:
        minio_client = MinIOClient(
            endpoint=settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE
        )
        minio_client.ensure_bucket(settings.MINIO_BUCKET)
        logger.info(f"Connected to MinIO at {settings.MINIO_ENDPOINT}")
        logger.info(f"Bucket ready: {settings.MINIO_BUCKET}")
    except Exception as e:
        logger.error(f"Failed to connect to MinIO: {e}")
        logger.warning("MinIO connection will be retried on first request")
    
    # Check if Kyber is available
    from app.crypto import KyberKEM
    if KyberKEM.is_available():
        logger.info(f"Kyber KEM available (variant: {settings.KYBER_VARIANT})")
        variants = KyberKEM.get_supported_variants()
        logger.info(f"Supported Kyber variants: {variants}")
    else:
        logger.warning("⚠️  liboqs-python not available!")
        logger.warning("Please install with: uv pip install liboqs-python")
        logger.warning("Or build from source: https://github.com/open-quantum-safe/liboqs-python")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Post-quantum cryptography file storage using CRYSTALS-Kyber KEM and AES-256-GCM",
    lifespan=lifespan
)

# Add CORS middleware (for local development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(ui_router)
app.include_router(keys_router)
app.include_router(files_router)

# Mount static files
try:
    app.mount("/static", StaticFiles(directory=str(settings.STATIC_DIR)), name="static")
    logger.info(f"Mounted static files from {settings.STATIC_DIR}")
except Exception as e:
    logger.warning(f"Could not mount static files: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info" if settings.DEBUG else "warning"
    )



