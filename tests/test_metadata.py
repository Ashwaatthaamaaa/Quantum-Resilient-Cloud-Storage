"""
Tests for metadata management
"""

import pytest
from pathlib import Path

from app.metadata import MetadataManager


class TestMetadataManager:
    """Tests for Pandas-based metadata manager"""
    
    @pytest.fixture
    def metadata_manager(self, tmp_path):
        """Create metadata manager with temporary CSV"""
        csv_path = tmp_path / "test_metadata.csv"
        return MetadataManager(csv_path)
    
    def test_initialization(self, metadata_manager):
        """Test metadata manager initialization"""
        assert metadata_manager is not None
        assert len(metadata_manager.df) == 0  # Empty initially
    
    def test_add_file(self, metadata_manager):
        """Test adding a file entry"""
        file_id = metadata_manager.add_file(
            original_filename="test.txt",
            minio_object_key="uuid-123.enc",
            size_original=1000,
            size_encrypted=1050,
            kem_ciphertext_b64="base64encodedciphertext",
            aes_nonce_b64="base64encodednonce",
            file_hash_sha256="abc123def456"
        )
        
        assert file_id is not None
        assert len(metadata_manager.df) == 1
    
    def test_get_file(self, metadata_manager):
        """Test retrieving a file entry"""
        # Add file
        file_id = metadata_manager.add_file(
            original_filename="document.pdf",
            minio_object_key="uuid-456.enc",
            size_original=5000,
            size_encrypted=5100,
            kem_ciphertext_b64="ciphertext123",
            aes_nonce_b64="nonce123",
            file_hash_sha256="hash123"
        )
        
        # Retrieve
        file_meta = metadata_manager.get_file(file_id)
        
        assert file_meta is not None
        assert file_meta["file_id"] == file_id
        assert file_meta["original_filename"] == "document.pdf"
        assert file_meta["size_original"] == 5000
    
    def test_get_nonexistent_file(self, metadata_manager):
        """Test retrieving non-existent file"""
        result = metadata_manager.get_file("nonexistent-uuid")
        assert result is None
    
    def test_list_files(self, metadata_manager):
        """Test listing all files"""
        # Add multiple files
        for i in range(3):
            metadata_manager.add_file(
                original_filename=f"file{i}.txt",
                minio_object_key=f"uuid-{i}.enc",
                size_original=100 * i,
                size_encrypted=110 * i,
                kem_ciphertext_b64=f"cipher{i}",
                aes_nonce_b64=f"nonce{i}",
                file_hash_sha256=f"hash{i}"
            )
        
        files = metadata_manager.list_files()
        assert len(files) == 3
    
    def test_delete_file(self, metadata_manager):
        """Test deleting a file entry"""
        # Add file
        file_id = metadata_manager.add_file(
            original_filename="delete_me.txt",
            minio_object_key="uuid-delete.enc",
            size_original=100,
            size_encrypted=120,
            kem_ciphertext_b64="cipher",
            aes_nonce_b64="nonce",
            file_hash_sha256="hash"
        )
        
        # Delete
        deleted = metadata_manager.delete_file(file_id)
        assert deleted is True
        
        # Verify deletion
        assert metadata_manager.get_file(file_id) is None
        assert len(metadata_manager.df) == 0
    
    def test_delete_nonexistent_file(self, metadata_manager):
        """Test deleting non-existent file"""
        deleted = metadata_manager.delete_file("nonexistent-uuid")
        assert deleted is False
    
    def test_file_exists(self, metadata_manager):
        """Test checking if file exists"""
        # Add file
        file_id = metadata_manager.add_file(
            original_filename="exists.txt",
            minio_object_key="uuid-exists.enc",
            size_original=100,
            size_encrypted=120,
            kem_ciphertext_b64="cipher",
            aes_nonce_b64="nonce",
            file_hash_sha256="hash"
        )
        
        assert metadata_manager.file_exists(file_id) is True
        assert metadata_manager.file_exists("nonexistent") is False
    
    def test_get_statistics(self, metadata_manager):
        """Test getting statistics"""
        # Initially empty
        stats = metadata_manager.get_statistics()
        assert stats["total_files"] == 0
        assert stats["total_bytes_original"] == 0
        assert stats["total_bytes_encrypted"] == 0
        
        # Add files
        metadata_manager.add_file(
            original_filename="file1.txt",
            minio_object_key="uuid-1.enc",
            size_original=1000,
            size_encrypted=1100,
            kem_ciphertext_b64="cipher1",
            aes_nonce_b64="nonce1",
            file_hash_sha256="hash1"
        )
        
        metadata_manager.add_file(
            original_filename="file2.txt",
            minio_object_key="uuid-2.enc",
            size_original=2000,
            size_encrypted=2200,
            kem_ciphertext_b64="cipher2",
            aes_nonce_b64="nonce2",
            file_hash_sha256="hash2"
        )
        
        stats = metadata_manager.get_statistics()
        assert stats["total_files"] == 2
        assert stats["total_bytes_original"] == 3000
        assert stats["total_bytes_encrypted"] == 3300
    
    def test_persistence(self, tmp_path):
        """Test that metadata persists to CSV"""
        csv_path = tmp_path / "persist_test.csv"
        
        # Create manager and add file
        manager1 = MetadataManager(csv_path)
        file_id = manager1.add_file(
            original_filename="persist.txt",
            minio_object_key="uuid-persist.enc",
            size_original=500,
            size_encrypted=550,
            kem_ciphertext_b64="cipher",
            aes_nonce_b64="nonce",
            file_hash_sha256="hash"
        )
        
        # CSV should exist
        assert csv_path.exists()
        
        # Create new manager from same CSV
        manager2 = MetadataManager(csv_path)
        
        # Should load existing data
        assert len(manager2.df) == 1
        file_meta = manager2.get_file(file_id)
        assert file_meta is not None
        assert file_meta["original_filename"] == "persist.txt"


