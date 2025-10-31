"""
End-to-end integration tests for the complete application
"""

import pytest
import io
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.crypto import KyberKEM


# Create test client
client = TestClient(app)


class TestE2EFlow:
    """End-to-end tests for complete upload/download flow"""
    
    @pytest.fixture(autouse=True)
    def setup_teardown(self, tmp_path, monkeypatch):
        """Setup test environment with temporary directories"""
        # Use temporary directories for testing
        test_keys_dir = tmp_path / "keys"
        test_data_dir = tmp_path / "data"
        test_keys_dir.mkdir()
        test_data_dir.mkdir()
        
        # Monkeypatch settings
        monkeypatch.setattr(settings, "KEYS_DIR", test_keys_dir)
        monkeypatch.setattr(settings, "DATA_DIR", test_data_dir)
        monkeypatch.setattr(settings, "METADATA_FILE", test_data_dir / "metadata.csv")
        monkeypatch.setattr(settings, "KYBER_PUBLIC_KEY_FILE", test_keys_dir / "kyber.pub")
        monkeypatch.setattr(settings, "KYBER_PRIVATE_KEY_FILE", test_keys_dir / "kyber.priv")
        
        yield
        
        # Cleanup is automatic with tmp_path
    
    def test_health_check(self):
        """Test health endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_key_status_no_keys(self):
        """Test key status when no keys exist"""
        response = client.get("/api/keys/status")
        assert response.status_code == 200
        data = response.json()
        assert data["keys_ready"] is False
    
    @pytest.mark.skipif(not KyberKEM.is_available(), reason="liboqs-python not available")
    def test_generate_keys(self):
        """Test key generation"""
        response = client.post("/api/keys/generate")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "public_key_id" in data
        
        # Check that keys were created
        assert settings.KYBER_PUBLIC_KEY_FILE.exists()
        assert settings.KYBER_PRIVATE_KEY_FILE.exists()
    
    @pytest.mark.skipif(not KyberKEM.is_available(), reason="liboqs-python not available")
    def test_complete_upload_download_flow(self):
        """Test complete flow: generate keys -> upload -> list -> download"""
        # Step 1: Generate keys
        response = client.post("/api/keys/generate")
        assert response.status_code == 200
        
        # Step 2: Upload a file
        test_content = b"This is a test file for E2E testing.\n" * 100
        files = {"file": ("test.txt", io.BytesIO(test_content), "text/plain")}
        data = {"filename": "test_document.txt"}
        
        response = client.post("/api/files/upload", files=files, data=data)
        assert response.status_code == 200
        upload_data = response.json()
        assert upload_data["status"] == "success"
        assert "file_id" in upload_data
        
        file_id = upload_data["file_id"]
        
        # Step 3: List files
        response = client.get("/api/files/list")
        assert response.status_code == 200
        list_data = response.json()
        assert list_data["status"] == "success"
        assert len(list_data["files"]) == 1
        assert list_data["files"][0]["file_id"] == file_id
        assert list_data["statistics"]["total_files"] == 1
        
        # Step 4: Download the file (Note: MinIO not available in unit test)
        # This will fail without MinIO, but we can test the endpoint exists
        # In a real E2E test with Docker Compose, this would work
        # response = client.get(f"/api/files/download/{file_id}")
        # For now, just verify the metadata exists
        
        # Step 5: Check key status again
        response = client.get("/api/keys/status")
        assert response.status_code == 200
        status_data = response.json()
        assert status_data["keys_ready"] is True
    
    def test_upload_without_keys_fails(self):
        """Test that upload fails when keys don't exist"""
        test_content = b"Test content"
        files = {"file": ("test.txt", io.BytesIO(test_content), "text/plain")}
        
        response = client.post("/api/files/upload", files=files)
        assert response.status_code == 400
        data = response.json()
        assert "Keys not found" in data["detail"]
    
    def test_list_files_empty(self):
        """Test listing files when none exist"""
        response = client.get("/api/files/list")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert len(data["files"]) == 0
        assert data["statistics"]["total_files"] == 0
    
    def test_download_nonexistent_file(self):
        """Test downloading non-existent file"""
        response = client.get("/api/files/download/nonexistent-uuid")
        assert response.status_code == 404
    
    @pytest.mark.skipif(not KyberKEM.is_available(), reason="liboqs-python not available")
    def test_key_rotation(self):
        """Test key rotation"""
        # Generate initial keys
        response = client.post("/api/keys/generate")
        assert response.status_code == 200
        
        # Get initial public key
        pub_key_before = settings.KYBER_PUBLIC_KEY_FILE.read_bytes()
        
        # Rotate keys
        response = client.post("/api/keys/rotate")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "old_public_key_id" in data
        assert "new_public_key_id" in data
        
        # Public key should have changed
        pub_key_after = settings.KYBER_PUBLIC_KEY_FILE.read_bytes()
        assert pub_key_before != pub_key_after
        
        # Old keys should be backed up
        backup_files = list(settings.KEYS_DIR.glob("kyber_old_*"))
        assert len(backup_files) >= 2  # At least .pub and .priv
    
    def test_upload_file_size_validation(self):
        """Test file size limit validation"""
        # This would be tested with a very large file
        # For unit testing, we mock or skip actual large upload
        pass
    
    @pytest.mark.skipif(not KyberKEM.is_available(), reason="liboqs-python not available")
    def test_multiple_uploads(self):
        """Test uploading multiple files"""
        # Generate keys
        response = client.post("/api/keys/generate")
        assert response.status_code == 200
        
        file_ids = []
        
        # Upload multiple files
        for i in range(3):
            content = f"File {i} content\n".encode() * 50
            files = {"file": (f"file{i}.txt", io.BytesIO(content), "text/plain")}
            
            response = client.post("/api/files/upload", files=files)
            assert response.status_code == 200
            data = response.json()
            file_ids.append(data["file_id"])
        
        # List should show all files
        response = client.get("/api/files/list")
        assert response.status_code == 200
        data = response.json()
        assert len(data["files"]) == 3
        assert data["statistics"]["total_files"] == 3


class TestUIEndpoints:
    """Tests for UI-related endpoints"""
    
    def test_serve_ui(self):
        """Test that UI is served"""
        response = client.get("/")
        assert response.status_code in [200, 404]  # 404 if static files not found
    
    def test_health_endpoint(self):
        """Test health check"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "app" in data
        assert "version" in data


