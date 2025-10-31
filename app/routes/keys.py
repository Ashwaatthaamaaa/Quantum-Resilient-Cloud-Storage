"""
Key management routes
"""

import logging
import shutil
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.crypto import KyberKEM

router = APIRouter(prefix="/api/keys", tags=["keys"])
logger = logging.getLogger(__name__)


@router.post("/generate")
async def generate_keys():
    """
    Generate a new Kyber keypair
    
    Saves keys to configured paths and returns public key ID
    """
    try:
        # Check if liboqs is available
        if not KyberKEM.is_available():
            raise HTTPException(
                status_code=500,
                detail="Kyber KEM not available. Please install liboqs-python."
            )
        
        # Initialize Kyber
        kyber = KyberKEM(variant=settings.KYBER_VARIANT)
        
        # Generate keypair
        public_key, private_key = kyber.generate_keypair()
        
        # Backup existing keys if they exist
        if settings.KYBER_PUBLIC_KEY_FILE.exists() and settings.KYBER_PRIVATE_KEY_FILE.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_pub = settings.KEYS_DIR / f"kyber_old_{timestamp}.pub"
            backup_priv = settings.KEYS_DIR / f"kyber_old_{timestamp}.priv"
            
            shutil.copy2(settings.KYBER_PUBLIC_KEY_FILE, backup_pub)
            shutil.copy2(settings.KYBER_PRIVATE_KEY_FILE, backup_priv)
            logger.info(f"Backed up existing keys to *_old_{timestamp}.*")
        
        # Save new keypair
        kyber.save_keypair(
            public_key, 
            private_key,
            settings.KYBER_PUBLIC_KEY_FILE,
            settings.KYBER_PRIVATE_KEY_FILE
        )
        
        # Generate public key ID
        public_key_id = f"kyber_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        return {
            "status": "success",
            "public_key_id": public_key_id,
            "variant": settings.KYBER_VARIANT,
            "message": "Keypair generated successfully",
            "public_key_path": str(settings.KYBER_PUBLIC_KEY_FILE),
            "private_key_path": str(settings.KYBER_PRIVATE_KEY_FILE)
        }
        
    except Exception as e:
        logger.error(f"Failed to generate keys: {e}")
        raise HTTPException(status_code=500, detail=f"Key generation failed: {str(e)}")


@router.post("/rotate")
async def rotate_keys():
    """
    Rotate Kyber keypair
    
    Note: This generates a new keypair but does NOT re-encrypt existing files.
    Files encrypted with the old key will still require the old key for decryption.
    The old keys are backed up with timestamp suffix.
    """
    try:
        # Check if keys exist
        if not settings.KYBER_PUBLIC_KEY_FILE.exists() or not settings.KYBER_PRIVATE_KEY_FILE.exists():
            raise HTTPException(
                status_code=404,
                detail="No existing keys found. Please generate keys first."
            )
        
        # Backup old keys
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        old_public_key_id = f"kyber_old_{timestamp}"
        
        backup_pub = settings.KEYS_DIR / f"kyber_old_{timestamp}.pub"
        backup_priv = settings.KEYS_DIR / f"kyber_old_{timestamp}.priv"
        
        shutil.copy2(settings.KYBER_PUBLIC_KEY_FILE, backup_pub)
        shutil.copy2(settings.KYBER_PRIVATE_KEY_FILE, backup_priv)
        logger.info(f"Backed up old keys to {backup_pub} and {backup_priv}")
        
        # Generate new keypair
        kyber = KyberKEM(variant=settings.KYBER_VARIANT)
        public_key, private_key = kyber.generate_keypair()
        
        # Save new keypair
        kyber.save_keypair(
            public_key,
            private_key,
            settings.KYBER_PUBLIC_KEY_FILE,
            settings.KYBER_PRIVATE_KEY_FILE
        )
        
        new_public_key_id = f"kyber_{timestamp}"
        
        return {
            "status": "success",
            "old_public_key_id": old_public_key_id,
            "new_public_key_id": new_public_key_id,
            "message": "Keys rotated successfully. Note: Existing files remain encrypted with old keys.",
            "warning": "To decrypt old files, use the backed-up private key."
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to rotate keys: {e}")
        raise HTTPException(status_code=500, detail=f"Key rotation failed: {str(e)}")


@router.get("/status")
async def key_status():
    """
    Check if keys exist and get key information
    """
    public_key_exists = settings.KYBER_PUBLIC_KEY_FILE.exists()
    private_key_exists = settings.KYBER_PRIVATE_KEY_FILE.exists()
    
    keys_ready = public_key_exists and private_key_exists
    
    # Get key sizes if they exist
    public_key_size = settings.KYBER_PUBLIC_KEY_FILE.stat().st_size if public_key_exists else 0
    private_key_size = settings.KYBER_PRIVATE_KEY_FILE.stat().st_size if private_key_exists else 0
    
    return {
        "keys_ready": keys_ready,
        "public_key_exists": public_key_exists,
        "private_key_exists": private_key_exists,
        "public_key_size": public_key_size,
        "private_key_size": private_key_size,
        "variant": settings.KYBER_VARIANT,
        "liboqs_available": KyberKEM.is_available()
    }



