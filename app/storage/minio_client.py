"""
MinIO client for S3-compatible object storage
"""

import io
import logging
from typing import Optional
from pathlib import Path

from minio import Minio
from minio.error import S3Error

logger = logging.getLogger(__name__)


class MinIOClient:
    """
    MinIO S3-compatible storage client
    
    Handles:
    - Bucket creation and management
    - Object upload and download
    - Object deletion
    """
    
    def __init__(self, endpoint: str, access_key: str, secret_key: str,
                 secure: bool = False):
        """
        Initialize MinIO client
        
        Args:
            endpoint: MinIO endpoint (host:port)
            access_key: Access key
            secret_key: Secret key
            secure: Use HTTPS (default: False for local)
        """
        self.endpoint = endpoint
        self.client = Minio(
            endpoint=endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure
        )
        logger.info(f"Initialized MinIO client for {endpoint} (secure={secure})")
    
    def ensure_bucket(self, bucket_name: str) -> bool:
        """
        Ensure bucket exists, create if it doesn't
        
        Args:
            bucket_name: Name of the bucket
            
        Returns:
            True if bucket exists or was created
        """
        try:
            if not self.client.bucket_exists(bucket_name):
                self.client.make_bucket(bucket_name)
                logger.info(f"Created bucket: {bucket_name}")
            else:
                logger.debug(f"Bucket already exists: {bucket_name}")
            return True
            
        except S3Error as e:
            logger.error(f"Failed to ensure bucket {bucket_name}: {e}")
            raise
    
    def upload_object(self, bucket_name: str, object_name: str, 
                     data: bytes, content_type: str = "application/octet-stream") -> bool:
        """
        Upload object to MinIO
        
        Args:
            bucket_name: Target bucket
            object_name: Object key/name
            data: Binary data to upload
            content_type: MIME type
            
        Returns:
            True if successful
        """
        try:
            # Convert bytes to file-like object
            data_stream = io.BytesIO(data)
            data_length = len(data)
            
            # Upload
            self.client.put_object(
                bucket_name=bucket_name,
                object_name=object_name,
                data=data_stream,
                length=data_length,
                content_type=content_type
            )
            
            logger.info(f"Uploaded {data_length} bytes to {bucket_name}/{object_name}")
            return True
            
        except S3Error as e:
            logger.error(f"Failed to upload object {object_name}: {e}")
            raise
    
    def download_object(self, bucket_name: str, object_name: str) -> bytes:
        """
        Download object from MinIO
        
        Args:
            bucket_name: Source bucket
            object_name: Object key/name
            
        Returns:
            Binary data
        """
        try:
            response = self.client.get_object(bucket_name, object_name)
            data = response.read()
            response.close()
            response.release_conn()
            
            logger.info(f"Downloaded {len(data)} bytes from {bucket_name}/{object_name}")
            return data
            
        except S3Error as e:
            logger.error(f"Failed to download object {object_name}: {e}")
            raise
    
    def delete_object(self, bucket_name: str, object_name: str) -> bool:
        """
        Delete object from MinIO
        
        Args:
            bucket_name: Target bucket
            object_name: Object key/name
            
        Returns:
            True if successful
        """
        try:
            self.client.remove_object(bucket_name, object_name)
            logger.info(f"Deleted {bucket_name}/{object_name}")
            return True
            
        except S3Error as e:
            logger.error(f"Failed to delete object {object_name}: {e}")
            raise
    
    def object_exists(self, bucket_name: str, object_name: str) -> bool:
        """
        Check if object exists
        
        Args:
            bucket_name: Target bucket
            object_name: Object key/name
            
        Returns:
            True if object exists
        """
        try:
            self.client.stat_object(bucket_name, object_name)
            return True
        except S3Error:
            return False
    
    def list_objects(self, bucket_name: str, prefix: Optional[str] = None) -> list:
        """
        List objects in bucket
        
        Args:
            bucket_name: Target bucket
            prefix: Optional prefix filter
            
        Returns:
            List of object names
        """
        try:
            objects = self.client.list_objects(bucket_name, prefix=prefix)
            object_names = [obj.object_name for obj in objects]
            logger.debug(f"Listed {len(object_names)} objects in {bucket_name}")
            return object_names
            
        except S3Error as e:
            logger.error(f"Failed to list objects in {bucket_name}: {e}")
            raise
    
    def get_object_size(self, bucket_name: str, object_name: str) -> int:
        """
        Get object size in bytes
        
        Args:
            bucket_name: Target bucket
            object_name: Object key/name
            
        Returns:
            Size in bytes
        """
        try:
            stat = self.client.stat_object(bucket_name, object_name)
            return stat.size
        except S3Error as e:
            logger.error(f"Failed to stat object {object_name}: {e}")
            raise



