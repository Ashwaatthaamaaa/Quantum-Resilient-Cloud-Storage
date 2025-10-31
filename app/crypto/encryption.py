"""
AES-256-GCM Authenticated Encryption

Provides symmetric encryption with authentication using AES in GCM mode.
"""

import os
import logging
from typing import Tuple

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend

logger = logging.getLogger(__name__)


class AESGCMEncryption:
    """
    AES-256-GCM Authenticated Encryption
    
    Provides:
    - Authenticated encryption (confidentiality + integrity)
    - Nonce-based (each encryption uses unique nonce)
    - Fast and secure
    """
    
    # AES-256 uses 32-byte keys
    KEY_SIZE = 32  # 256 bits
    
    # GCM nonce size (96 bits recommended)
    NONCE_SIZE = 12  # 96 bits
    
    def __init__(self):
        """Initialize AES-GCM encryption"""
        logger.info("Initialized AES-256-GCM encryption")
    
    @staticmethod
    def generate_key() -> bytes:
        """
        Generate a random AES-256 key
        
        Returns:
            32-byte random key
        """
        key = os.urandom(AESGCMEncryption.KEY_SIZE)
        logger.debug(f"Generated AES-256 key ({len(key)} bytes)")
        return key
    
    @staticmethod
    def encrypt(plaintext: bytes, key: bytes, associated_data: bytes = b"") -> Tuple[bytes, bytes]:
        """
        Encrypt data with AES-256-GCM
        
        Args:
            plaintext: Data to encrypt
            key: 32-byte AES key
            associated_data: Additional authenticated data (optional)
            
        Returns:
            Tuple of (nonce, ciphertext)
            The ciphertext includes the authentication tag
        """
        if len(key) != AESGCMEncryption.KEY_SIZE:
            raise ValueError(f"Key must be {AESGCMEncryption.KEY_SIZE} bytes")
        
        try:
            # Generate random nonce
            nonce = os.urandom(AESGCMEncryption.NONCE_SIZE)
            
            # Create AES-GCM cipher
            aesgcm = AESGCM(key)
            
            # Encrypt (includes authentication tag in ciphertext)
            ciphertext = aesgcm.encrypt(nonce, plaintext, associated_data)
            
            logger.debug(f"Encrypted {len(plaintext)} bytes -> {len(ciphertext)} bytes (with auth tag)")
            return nonce, ciphertext
            
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise
    
    @staticmethod
    def decrypt(ciphertext: bytes, key: bytes, nonce: bytes, 
                associated_data: bytes = b"") -> bytes:
        """
        Decrypt data with AES-256-GCM
        
        Args:
            ciphertext: Encrypted data (includes auth tag)
            key: 32-byte AES key
            nonce: Nonce used during encryption
            associated_data: Additional authenticated data (must match encryption)
            
        Returns:
            Decrypted plaintext
            
        Raises:
            cryptography.exceptions.InvalidTag: If authentication fails
        """
        if len(key) != AESGCMEncryption.KEY_SIZE:
            raise ValueError(f"Key must be {AESGCMEncryption.KEY_SIZE} bytes")
        
        if len(nonce) != AESGCMEncryption.NONCE_SIZE:
            raise ValueError(f"Nonce must be {AESGCMEncryption.NONCE_SIZE} bytes")
        
        try:
            # Create AES-GCM cipher
            aesgcm = AESGCM(key)
            
            # Decrypt and verify authentication tag
            plaintext = aesgcm.decrypt(nonce, ciphertext, associated_data)
            
            logger.debug(f"Decrypted {len(ciphertext)} bytes -> {len(plaintext)} bytes")
            return plaintext
            
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise
    
    @staticmethod
    def encrypt_file(file_data: bytes, key: bytes) -> Tuple[bytes, bytes]:
        """
        Convenience method to encrypt a file
        
        Args:
            file_data: File contents as bytes
            key: AES-256 key
            
        Returns:
            Tuple of (nonce, encrypted_data)
        """
        return AESGCMEncryption.encrypt(file_data, key)
    
    @staticmethod
    def decrypt_file(encrypted_data: bytes, key: bytes, nonce: bytes) -> bytes:
        """
        Convenience method to decrypt a file
        
        Args:
            encrypted_data: Encrypted file data
            key: AES-256 key
            nonce: Nonce from encryption
            
        Returns:
            Decrypted file contents
        """
        return AESGCMEncryption.decrypt(encrypted_data, key, nonce)


def compute_sha256(data: bytes) -> str:
    """
    Compute SHA-256 hash of data
    
    Args:
        data: Input data
        
    Returns:
        Hex-encoded hash string
    """
    digest = hashes.Hash(hashes.SHA256(), backend=default_backend())
    digest.update(data)
    return digest.finalize().hex()



