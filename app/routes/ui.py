"""
UI serving routes
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, FileResponse
from pathlib import Path

from app.config import settings

router = APIRouter(tags=["ui"])


@router.get("/", response_class=HTMLResponse)
async def serve_ui():
    """Serve the main UI page"""
    index_path = settings.STATIC_DIR / "index.html"
    
    if not index_path.exists():
        return HTMLResponse(
            content="<h1>UI not found</h1><p>Please ensure static files are properly deployed.</p>",
            status_code=404
        )
    
    with open(index_path, 'r') as f:
        return HTMLResponse(content=f.read())


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION
    }



