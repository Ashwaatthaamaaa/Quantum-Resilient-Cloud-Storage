"""
FastAPI routes for Quantum-Resilient Cloud Storage
"""

from .keys import router as keys_router
from .files import router as files_router
from .ui import router as ui_router

__all__ = ["keys_router", "files_router", "ui_router"]



