"""
File upload, download, and management routes
"""

import base64
import logging
from typing import Optional

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse
import io

from app.config import settings
from app.crypto import KyberKEM, AESGCMEncryption
from app.crypto.encryption import compute_sha256
from app.storage import MinIOClient
from app.metadata import MetadataManager

router = APIRouter(prefix="/api/files", tags=["files"])
logger = logging.getLogger(__name__)

# Initialize clients (will be done at startup in main.py, but define here for reference)
minio_client: Optional[MinIOClient] = None
metadata_manager: Optional[MetadataManager] = None


def get_minio_client() -> MinIOClient:
    """Get or create MinIO client"""
    global minio_client
    if minio_client is None:
        minio_client = MinIOClient(
            endpoint=settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE
        )
        # Ensure bucket exists
        minio_client.ensure_bucket(settings.MINIO_BUCKET)
    return minio_client


def get_metadata_manager() -> MetadataManager:
    """Get or create metadata manager"""
    global metadata_manager
    if metadata_manager is None:
        metadata_manager = MetadataManager(settings.METADATA_FILE)
    return metadata_manager


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    filename: Optional[str] = Form(None)
):
    """
    Upload and encrypt a file
    
    Flow:
    1. Read file data
    2. Generate random AES-256 key
    3. Encrypt file with AES-GCM
    4. Encapsulate AES key with Kyber public key
    5. Store encrypted file in MinIO
    6. Store metadata (including KEM ciphertext) in CSV
    """
    try:
        # Check if keys exist
        if not settings.KYBER_PUBLIC_KEY_FILE.exists() or not settings.KYBER_PRIVATE_KEY_FILE.exists():
            raise HTTPException(
                status_code=400,
                detail="Keys not found. Please generate keys first using POST /api/keys/generate"
            )
        
        # Use provided filename or fall back to uploaded filename
        original_filename = filename or file.filename or "unknown"
        
        # Read file data
        file_data = await file.read()
        size_original = len(file_data)
        
        # Check file size
        if size_original > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE} bytes"
            )
        
        logger.info(f"Uploading file: {original_filename} ({size_original} bytes)")
        
        # Compute hash of original file
        file_hash = compute_sha256(file_data)
        
        # Step 1: Generate random AES key
        aes_key = AESGCMEncryption.generate_key()
        
        # Step 2: Encrypt file with AES-GCM
        aes_nonce, encrypted_data = AESGCMEncryption.encrypt_file(file_data, aes_key)
        size_encrypted = len(encrypted_data)
        
        logger.info(f"Encrypted file: {size_original} -> {size_encrypted} bytes")
        
        # Step 3: Encapsulate AES key with Kyber public key
        kyber = KyberKEM(variant=settings.KYBER_VARIANT)
        public_key, _ = kyber.load_keypair(
            settings.KYBER_PUBLIC_KEY_FILE,
            settings.KYBER_PRIVATE_KEY_FILE
        )
        
        # Encapsulate: Use the first 32 bytes of shared_secret as our AES key wrapper
        # For simplicity, we'll encrypt the AES key directly using the KEM
        # In practice: kem_ciphertext protects a shared secret, which we use to derive/wrap the AES key
        kem_ciphertext, shared_secret = kyber.encapsulate(public_key)
        
        # XOR AES key with first 32 bytes of shared secret for simple key wrapping
        # This is a simplified approach; production should use proper KDF
        wrapped_key = bytes(a ^ b for a, b in zip(aes_key, shared_secret[:32]))
        
        logger.info(f"Encapsulated AES key ({len(kem_ciphertext)} bytes ciphertext)")
        
        # Step 4: Upload encrypted file to MinIO
        minio = get_minio_client()
        
        # Generate unique object key
        import uuid
        object_key = f"{uuid.uuid4()}.enc"
        
        minio.upload_object(
            bucket_name=settings.MINIO_BUCKET,
            object_name=object_key,
            data=encrypted_data,
            content_type="application/octet-stream"
        )
        
        logger.info(f"Uploaded to MinIO: {object_key}")
        
        # Step 5: Store metadata
        metadata = get_metadata_manager()
        
        # Encode binary data as base64 for CSV storage
        # Store both KEM ciphertext and wrapped key in a length-prefixed format:
        # [4-byte big-endian kem_len] [kem_ciphertext bytes] [wrapped_key bytes]
        kem_payload = len(kem_ciphertext).to_bytes(4, byteorder='big') + kem_ciphertext + wrapped_key
        kem_ciphertext_b64 = base64.b64encode(kem_payload).decode('utf-8')
        aes_nonce_b64 = base64.b64encode(aes_nonce).decode('utf-8')
        
        file_id = metadata.add_file(
            original_filename=original_filename,
            minio_object_key=object_key,
            size_original=size_original,
            size_encrypted=size_encrypted,
            kem_ciphertext_b64=kem_ciphertext_b64,
            aes_nonce_b64=aes_nonce_b64,
            file_hash_sha256=file_hash
        )
        
        logger.info(f"File uploaded successfully: {file_id}")
        
        return {
            "status": "success",
            "file_id": file_id,
            "original_filename": original_filename,
            "size_original": size_original,
            "size_encrypted": size_encrypted,
            "file_hash_sha256": file_hash,
            "message": "File uploaded and encrypted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.get("/download/{file_id}")
async def download_file(file_id: str):
    """
    Download and decrypt a file
    
    Flow:
    1. Retrieve metadata (including KEM ciphertext and nonce)
    2. Decapsulate AES key using Kyber private key
    3. Download encrypted file from MinIO
    4. Decrypt with AES-GCM
    5. Return decrypted file
    """
    try:
        # Get metadata
        metadata = get_metadata_manager()
        file_meta = metadata.get_file(file_id)
        
        if not file_meta:
            raise HTTPException(status_code=404, detail="File not found")
        
        logger.info(f"Downloading file: {file_id} ({file_meta['original_filename']})")
        
        # Decode KEM ciphertext and wrapped key
        kem_data = base64.b64decode(file_meta['kem_ciphertext_b64'])
        # Preferred format: length-prefixed (backward compatible with legacy '|' delimited)
        kem_ciphertext = None
        wrapped_key = None
        try:
            if len(kem_data) >= 4:
                kem_len = int.from_bytes(kem_data[:4], byteorder='big')
                if 4 + kem_len <= len(kem_data):
                    kem_ciphertext = kem_data[4:4 + kem_len]
                    wrapped_key = kem_data[4 + kem_len:]
        except Exception:
            kem_ciphertext = None
            wrapped_key = None

        # Fallback: legacy delimiter-based format
        if kem_ciphertext is None or wrapped_key is None or len(wrapped_key) == 0:
            parts = kem_data.split(b"|", 1)
            if len(parts) != 2:
                logger.error("Invalid KEM metadata format")
                raise HTTPException(status_code=500, detail="Corrupted KEM metadata")
            kem_ciphertext, wrapped_key = parts[0], parts[1]
        
        # Decode AES nonce
        aes_nonce = base64.b64decode(file_meta['aes_nonce_b64'])
        
        # Step 1: Decapsulate to recover shared secret
        kyber = KyberKEM(variant=settings.KYBER_VARIANT)
        _, private_key = kyber.load_keypair(
            settings.KYBER_PUBLIC_KEY_FILE,
            settings.KYBER_PRIVATE_KEY_FILE
        )
        
        shared_secret = kyber.decapsulate(kem_ciphertext, private_key)
        
        # Step 2: Unwrap AES key
        aes_key = bytes(a ^ b for a, b in zip(wrapped_key, shared_secret[:32]))
        
        logger.info(f"Decapsulated AES key")
        
        # Step 3: Download encrypted file from MinIO
        minio = get_minio_client()
        encrypted_data = minio.download_object(
            bucket_name=settings.MINIO_BUCKET,
            object_name=file_meta['minio_object_key']
        )
        
        logger.info(f"Downloaded from MinIO: {file_meta['minio_object_key']}")
        
        # Step 4: Decrypt file
        decrypted_data = AESGCMEncryption.decrypt_file(encrypted_data, aes_key, aes_nonce)
        
        logger.info(f"Decrypted file: {len(decrypted_data)} bytes")
        
        # Verify hash
        computed_hash = compute_sha256(decrypted_data)
        if computed_hash != file_meta['file_hash_sha256']:
            logger.error(f"Hash mismatch! Expected {file_meta['file_hash_sha256']}, got {computed_hash}")
            raise HTTPException(status_code=500, detail="File integrity check failed")
        
        # Step 5: Return file as stream
        return StreamingResponse(
            io.BytesIO(decrypted_data),
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f"attachment; filename=\"{file_meta['original_filename']}\""
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Download failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Download failed: {str(e)}")


@router.get("/list")
async def list_files():
    """
    List all uploaded files with metadata
    """
    try:
        metadata = get_metadata_manager()
        files = metadata.list_files()
        stats = metadata.get_statistics()
        
        # Remove sensitive data (KEM ciphertext) from response
        safe_files = []
        for f in files:
            safe_files.append({
                "file_id": f["file_id"],
                "original_filename": f["original_filename"],
                "size_original": f["size_original"],
                "size_encrypted": f["size_encrypted"],
                "upload_timestamp": f["upload_timestamp"],
                "file_hash_sha256": f["file_hash_sha256"]
            })
        
        return {
            "status": "success",
            "files": safe_files,
            "statistics": stats
        }
        
    except Exception as e:
        logger.error(f"List files failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list files: {str(e)}")


@router.delete("/delete/{file_id}")
async def delete_file(file_id: str):
    """
    Delete a file (both from MinIO and metadata)
    """
    try:
        # Get metadata first
        metadata = get_metadata_manager()
        file_meta = metadata.get_file(file_id)
        
        if not file_meta:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Delete from MinIO
        minio = get_minio_client()
        minio.delete_object(
            bucket_name=settings.MINIO_BUCKET,
            object_name=file_meta['minio_object_key']
        )
        
        logger.info(f"Deleted from MinIO: {file_meta['minio_object_key']}")
        
        # Delete from metadata
        metadata.delete_file(file_id)
        
        logger.info(f"Deleted file: {file_id}")
        
        return {
            "status": "success",
            "message": f"File {file_id} deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete failed: {e}")
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")



