"""
Tests for cryptographic modules (Kyber KEM and AES-GCM)
"""

import pytest
import os
from pathlib import Path

from app.crypto import KyberKEM, AESGCMEncryption
from app.crypto.encryption import compute_sha256


class TestKyberKEM:
    """Tests for Kyber KEM"""
    
    @pytest.fixture
    def kyber(self):
        """Create Kyber KEM instance"""
        if not KyberKEM.is_available():
            pytest.skip("liboqs-python not available")
        return KyberKEM(variant="Kyber1024")
    
    def test_kyber_available(self):
        """Test that Kyber is available"""
        # This test will pass even if liboqs is not available (logs warning)
        available = KyberKEM.is_available()
        assert isinstance(available, bool)
    
    def test_generate_keypair(self, kyber):
        """Test keypair generation"""
        public_key, private_key = kyber.generate_keypair()
        
        assert isinstance(public_key, bytes)
        assert isinstance(private_key, bytes)
        assert len(public_key) > 0
        assert len(private_key) > 0
        # Kyber1024 public key is 1568 bytes, private key is 3168 bytes
        assert len(public_key) == 1568
        assert len(private_key) == 3168
    
    def test_encapsulation_decapsulation(self, kyber):
        """Test KEM encapsulation and decapsulation"""
        # Generate keypair
        public_key, private_key = kyber.generate_keypair()
        
        # Encapsulate
        ciphertext, shared_secret1 = kyber.encapsulate(public_key)
        
        assert isinstance(ciphertext, bytes)
        assert isinstance(shared_secret1, bytes)
        assert len(ciphertext) > 0
        assert len(shared_secret1) == 32  # Kyber shared secret is 32 bytes
        
        # Decapsulate
        shared_secret2 = kyber.decapsulate(ciphertext, private_key)
        
        assert isinstance(shared_secret2, bytes)
        assert len(shared_secret2) == 32
        
        # Shared secrets should match
        assert shared_secret1 == shared_secret2
    
    def test_save_load_keypair(self, kyber, tmp_path):
        """Test saving and loading keypair"""
        # Generate keypair
        public_key, private_key = kyber.generate_keypair()
        
        # Save to temporary files
        pub_path = tmp_path / "test.pub"
        priv_path = tmp_path / "test.priv"
        
        kyber.save_keypair(public_key, private_key, pub_path, priv_path)
        
        # Check files exist
        assert pub_path.exists()
        assert priv_path.exists()
        
        # Load keypair
        loaded_pub, loaded_priv = kyber.load_keypair(pub_path, priv_path)
        
        # Keys should match
        assert loaded_pub == public_key
        assert loaded_priv == private_key
    
    def test_different_ciphertexts(self, kyber):
        """Test that multiple encapsulations produce different ciphertexts"""
        public_key, _ = kyber.generate_keypair()
        
        ciphertext1, secret1 = kyber.encapsulate(public_key)
        ciphertext2, secret2 = kyber.encapsulate(public_key)
        
        # Ciphertexts should be different (randomized)
        assert ciphertext1 != ciphertext2
        # Shared secrets should also be different
        assert secret1 != secret2


class TestAESGCMEncryption:
    """Tests for AES-GCM encryption"""
    
    def test_generate_key(self):
        """Test AES key generation"""
        key = AESGCMEncryption.generate_key()
        
        assert isinstance(key, bytes)
        assert len(key) == 32  # 256 bits
    
    def test_encrypt_decrypt(self):
        """Test basic encryption and decryption"""
        plaintext = b"Hello, Quantum World!"
        key = AESGCMEncryption.generate_key()
        
        # Encrypt
        nonce, ciphertext = AESGCMEncryption.encrypt(plaintext, key)
        
        assert isinstance(nonce, bytes)
        assert isinstance(ciphertext, bytes)
        assert len(nonce) == 12  # 96 bits
        assert len(ciphertext) > len(plaintext)  # Includes auth tag (16 bytes)
        
        # Decrypt
        decrypted = AESGCMEncryption.decrypt(ciphertext, key, nonce)
        
        assert decrypted == plaintext
    
    def test_encrypt_decrypt_file(self):
        """Test file encryption and decryption"""
        file_data = b"This is test file data.\n" * 100
        key = AESGCMEncryption.generate_key()
        
        # Encrypt
        nonce, encrypted = AESGCMEncryption.encrypt_file(file_data, key)
        
        assert len(encrypted) > len(file_data)
        assert encrypted != file_data
        
        # Decrypt
        decrypted = AESGCMEncryption.decrypt_file(encrypted, key, nonce)
        
        assert decrypted == file_data
    
    def test_wrong_key_fails(self):
        """Test that wrong key causes decryption to fail"""
        plaintext = b"Secret data"
        key1 = AESGCMEncryption.generate_key()
        key2 = AESGCMEncryption.generate_key()
        
        nonce, ciphertext = AESGCMEncryption.encrypt(plaintext, key1)
        
        # Try to decrypt with wrong key
        with pytest.raises(Exception):  # InvalidTag exception
            AESGCMEncryption.decrypt(ciphertext, key2, nonce)
    
    def test_tampered_ciphertext_fails(self):
        """Test that tampering with ciphertext causes failure"""
        plaintext = b"Protected data"
        key = AESGCMEncryption.generate_key()
        
        nonce, ciphertext = AESGCMEncryption.encrypt(plaintext, key)
        
        # Tamper with ciphertext
        tampered = bytearray(ciphertext)
        tampered[0] ^= 1  # Flip one bit
        tampered = bytes(tampered)
        
        # Decryption should fail (authentication error)
        with pytest.raises(Exception):
            AESGCMEncryption.decrypt(tampered, key, nonce)
    
    def test_different_nonces(self):
        """Test that encryption produces different nonces each time"""
        plaintext = b"Same plaintext"
        key = AESGCMEncryption.generate_key()
        
        nonce1, ciphertext1 = AESGCMEncryption.encrypt(plaintext, key)
        nonce2, ciphertext2 = AESGCMEncryption.encrypt(plaintext, key)
        
        # Nonces should be different
        assert nonce1 != nonce2
        # Ciphertexts should be different (due to different nonces)
        assert ciphertext1 != ciphertext2


class TestSHA256:
    """Tests for SHA-256 hashing"""
    
    def test_compute_hash(self):
        """Test SHA-256 hash computation"""
        data = b"Test data"
        hash_value = compute_sha256(data)
        
        assert isinstance(hash_value, str)
        assert len(hash_value) == 64  # SHA-256 produces 64 hex characters
    
    def test_same_data_same_hash(self):
        """Test that same data produces same hash"""
        data = b"Consistent data"
        hash1 = compute_sha256(data)
        hash2 = compute_sha256(data)
        
        assert hash1 == hash2
    
    def test_different_data_different_hash(self):
        """Test that different data produces different hashes"""
        data1 = b"Data 1"
        data2 = b"Data 2"
        
        hash1 = compute_sha256(data1)
        hash2 = compute_sha256(data2)
        
        assert hash1 != hash2


class TestHybridCrypto:
    """Integration tests for hybrid Kyber + AES encryption"""
    
    @pytest.fixture
    def kyber(self):
        """Create Kyber KEM instance"""
        if not KyberKEM.is_available():
            pytest.skip("liboqs-python not available")
        return KyberKEM(variant="Kyber1024")
    
    def test_hybrid_encryption_flow(self, kyber):
        """Test the complete hybrid encryption flow"""
        # Original file data
        file_data = b"Sensitive file contents that need quantum protection" * 100
        
        # Step 1: Generate Kyber keypair
        public_key, private_key = kyber.generate_keypair()
        
        # Step 2: Generate AES key
        aes_key = AESGCMEncryption.generate_key()
        
        # Step 3: Encrypt file with AES
        aes_nonce, encrypted_file = AESGCMEncryption.encrypt_file(file_data, aes_key)
        
        # Step 4: Encapsulate AES key with Kyber
        kem_ciphertext, shared_secret = kyber.encapsulate(public_key)
        
        # Step 5: Wrap AES key with shared secret (simplified XOR)
        wrapped_key = bytes(a ^ b for a, b in zip(aes_key, shared_secret[:32]))
        
        # --- Now simulate download/decryption ---
        
        # Step 6: Decapsulate to recover shared secret
        recovered_secret = kyber.decapsulate(kem_ciphertext, private_key)
        assert recovered_secret == shared_secret
        
        # Step 7: Unwrap AES key
        recovered_aes_key = bytes(a ^ b for a, b in zip(wrapped_key, recovered_secret[:32]))
        assert recovered_aes_key == aes_key
        
        # Step 8: Decrypt file
        decrypted_file = AESGCMEncryption.decrypt_file(encrypted_file, recovered_aes_key, aes_nonce)
        
        # Verify
        assert decrypted_file == file_data


