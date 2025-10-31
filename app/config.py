"""
Configuration module for Quantum-Resilient Cloud Storage
"""

import os
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "Quantum-Resilient Cloud Storage"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Paths
    BASE_DIR: Path = Path(__file__).parent.parent
    KEYS_DIR: Path = BASE_DIR / "keys"
    DATA_DIR: Path = BASE_DIR / "data"
    STATIC_DIR: Path = BASE_DIR / "app" / "static"
    
    # MinIO Configuration
    MINIO_ENDPOINT: str = os.getenv("MINIO_ENDPOINT", "localhost:9000")
    MINIO_ACCESS_KEY: str = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
    MINIO_SECRET_KEY: str = os.getenv("MINIO_SECRET_KEY", "minioadmin123")
    MINIO_BUCKET: str = os.getenv("MINIO_BUCKET", "encrypted-files")
    MINIO_SECURE: bool = False  # HTTP for local demo
    
    # Metadata
    METADATA_FILE: Path = DATA_DIR / "metadata.csv"
    
    # Security
    MAX_UPLOAD_SIZE: int = 200 * 1024 * 1024  # 200 MB
    
    # Crypto
    KYBER_PUBLIC_KEY_FILE: Path = KEYS_DIR / "kyber.pub"
    KYBER_PRIVATE_KEY_FILE: Path = KEYS_DIR / "kyber.priv"
    KYBER_VARIANT: str = "Kyber1024"  # NIST Level 5
    
    # AES
    AES_KEY_SIZE: int = 32  # 256 bits
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    def ensure_directories(self):
        """Ensure all required directories exist"""
        self.KEYS_DIR.mkdir(parents=True, exist_ok=True)
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.STATIC_DIR.mkdir(parents=True, exist_ok=True)


# Global settings instance
settings = Settings()
settings.ensure_directories()



