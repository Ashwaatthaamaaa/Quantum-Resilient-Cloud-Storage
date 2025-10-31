"""
Metadata manager using Pandas DataFrames with CSV persistence
"""

import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

import pandas as pd

logger = logging.getLogger(__name__)


class MetadataManager:
    """
    Manage file metadata using Pandas DataFrame
    
    Schema:
    - file_id: Unique identifier (UUID)
    - original_filename: User-provided filename
    - minio_object_key: MinIO storage key
    - size_original: Original file size in bytes
    - size_encrypted: Encrypted file size in bytes
    - upload_timestamp: ISO 8601 timestamp
    - kem_ciphertext_b64: Base64-encoded Kyber KEM ciphertext
    - aes_nonce_b64: Base64-encoded AES-GCM nonce
    - file_hash_sha256: SHA-256 hash of original file
    """
    
    COLUMNS = [
        "file_id",
        "original_filename",
        "minio_object_key",
        "size_original",
        "size_encrypted",
        "upload_timestamp",
        "kem_ciphertext_b64",
        "aes_nonce_b64",
        "file_hash_sha256"
    ]
    
    def __init__(self, csv_path: Path):
        """
        Initialize metadata manager
        
        Args:
            csv_path: Path to CSV file for persistence
        """
        self.csv_path = csv_path
        self.df: pd.DataFrame = self._load_or_create()
        logger.info(f"Initialized MetadataManager with {len(self.df)} records")
    
    def _load_or_create(self) -> pd.DataFrame:
        """
        Load metadata from CSV or create new DataFrame
        
        Returns:
            Pandas DataFrame
        """
        if self.csv_path.exists():
            try:
                df = pd.read_csv(self.csv_path)
                logger.info(f"Loaded {len(df)} metadata records from {self.csv_path}")
                return df
            except Exception as e:
                logger.warning(f"Failed to load metadata CSV: {e}. Creating new.")
        
        # Create new DataFrame with schema
        df = pd.DataFrame(columns=self.COLUMNS)
        logger.info("Created new metadata DataFrame")
        return df
    
    def _save(self):
        """Persist DataFrame to CSV"""
        try:
            # Ensure directory exists
            self.csv_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save to CSV
            self.df.to_csv(self.csv_path, index=False)
            logger.debug(f"Saved {len(self.df)} metadata records to {self.csv_path}")
            
        except Exception as e:
            logger.error(f"Failed to save metadata: {e}")
            raise
    
    def add_file(self, 
                 original_filename: str,
                 minio_object_key: str,
                 size_original: int,
                 size_encrypted: int,
                 kem_ciphertext_b64: str,
                 aes_nonce_b64: str,
                 file_hash_sha256: str) -> str:
        """
        Add new file metadata entry
        
        Args:
            original_filename: Original filename
            minio_object_key: MinIO storage key
            size_original: Original size in bytes
            size_encrypted: Encrypted size in bytes
            kem_ciphertext_b64: Base64-encoded KEM ciphertext
            aes_nonce_b64: Base64-encoded AES nonce
            file_hash_sha256: SHA-256 hash
            
        Returns:
            file_id (UUID string)
        """
        file_id = str(uuid.uuid4())
        timestamp = datetime.utcnow().isoformat() + "Z"
        
        # Create new row
        new_row = {
            "file_id": file_id,
            "original_filename": original_filename,
            "minio_object_key": minio_object_key,
            "size_original": size_original,
            "size_encrypted": size_encrypted,
            "upload_timestamp": timestamp,
            "kem_ciphertext_b64": kem_ciphertext_b64,
            "aes_nonce_b64": aes_nonce_b64,
            "file_hash_sha256": file_hash_sha256
        }
        
        # Append to DataFrame
        self.df = pd.concat([self.df, pd.DataFrame([new_row])], ignore_index=True)
        
        # Persist
        self._save()
        
        logger.info(f"Added file metadata: {file_id} ({original_filename})")
        return file_id
    
    def get_file(self, file_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve file metadata by ID
        
        Args:
            file_id: File UUID
            
        Returns:
            Metadata dictionary or None if not found
        """
        result = self.df[self.df["file_id"] == file_id]
        
        if result.empty:
            logger.warning(f"File not found: {file_id}")
            return None
        
        # Convert to dict
        metadata = result.iloc[0].to_dict()
        logger.debug(f"Retrieved metadata for {file_id}")
        return metadata
    
    def list_files(self) -> List[Dict[str, Any]]:
        """
        List all files
        
        Returns:
            List of metadata dictionaries
        """
        # Convert DataFrame to list of dicts
        files = self.df.to_dict('records')
        logger.debug(f"Listed {len(files)} files")
        return files
    
    def delete_file(self, file_id: str) -> bool:
        """
        Delete file metadata
        
        Args:
            file_id: File UUID
            
        Returns:
            True if deleted, False if not found
        """
        initial_len = len(self.df)
        self.df = self.df[self.df["file_id"] != file_id]
        
        if len(self.df) < initial_len:
            self._save()
            logger.info(f"Deleted file metadata: {file_id}")
            return True
        else:
            logger.warning(f"File not found for deletion: {file_id}")
            return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get storage statistics
        
        Returns:
            Dictionary with stats (total_files, total_bytes_original, total_bytes_encrypted)
        """
        stats = {
            "total_files": len(self.df),
            "total_bytes_original": int(self.df["size_original"].sum()) if not self.df.empty else 0,
            "total_bytes_encrypted": int(self.df["size_encrypted"].sum()) if not self.df.empty else 0
        }
        
        logger.debug(f"Statistics: {stats}")
        return stats
    
    def file_exists(self, file_id: str) -> bool:
        """
        Check if file exists
        
        Args:
            file_id: File UUID
            
        Returns:
            True if exists
        """
        return not self.df[self.df["file_id"] == file_id].empty



