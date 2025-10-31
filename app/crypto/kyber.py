"""
Kyber KEM (Key Encapsulation Mechanism) wrapper

Provides post-quantum key encapsulation using CRYSTALS-Kyber.
Supports liboqs-python bindings with fallback mechanisms.
"""

import logging
import base64
from typing import Tuple, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Try to import liboqs
try:
    import oqs
    LIBOQS_AVAILABLE = True
    logger.info("liboqs-python successfully imported")
except (ImportError, RuntimeError) as e:
    LIBOQS_AVAILABLE = False
    logger.warning(f"liboqs-python not available: {e}")
    logger.warning("Kyber functionality will be disabled. This is expected in demo mode.")
    # Set oqs to None to prevent further import errors
    oqs = None


class KyberKEM:
    """
    Kyber Key Encapsulation Mechanism wrapper
    
    Provides methods for:
    - Key generation
    - Encapsulation (encrypt a shared secret)
    - Decapsulation (decrypt a shared secret)
    """
    
    def __init__(self, variant: str = "Kyber1024"):
        """
        Initialize Kyber KEM
        
        Args:
            variant: Kyber variant (Kyber512, Kyber768, Kyber1024)
        """
        if not LIBOQS_AVAILABLE or oqs is None:
            raise RuntimeError(
                "liboqs-python is not available. "
                "Please install it with: pip install liboqs-python"
            )
        
        self.variant = variant
        self.kem = oqs.KeyEncapsulation(variant)
        logger.info(f"Initialized Kyber KEM with variant: {variant}")
    
    def generate_keypair(self) -> Tuple[bytes, bytes]:
        """
        Generate a new Kyber keypair
        
        Returns:
            Tuple of (public_key, private_key) as bytes
        """
        try:
            public_key = self.kem.generate_keypair()
            private_key = self.kem.export_secret_key()
            
            logger.info(f"Generated Kyber keypair (pub: {len(public_key)} bytes, priv: {len(private_key)} bytes)")
            return public_key, private_key
            
        except Exception as e:
            logger.error(f"Failed to generate Kyber keypair: {e}")
            raise
    
    def save_keypair(self, public_key: bytes, private_key: bytes, 
                     public_path: Path, private_path: Path):
        """
        Save keypair to files
        
        Args:
            public_key: Public key bytes
            private_key: Private key bytes
            public_path: Path to save public key
            private_path: Path to save private key
        """
        try:
            # Save public key
            with open(public_path, 'wb') as f:
                f.write(public_key)
            logger.info(f"Saved public key to {public_path}")
            
            # Save private key
            with open(private_path, 'wb') as f:
                f.write(private_key)
            logger.info(f"Saved private key to {private_path}")
            
        except Exception as e:
            logger.error(f"Failed to save keypair: {e}")
            raise
    
    def load_keypair(self, public_path: Path, private_path: Path) -> Tuple[bytes, bytes]:
        """
        Load keypair from files
        
        Args:
            public_path: Path to public key file
            private_path: Path to private key file
            
        Returns:
            Tuple of (public_key, private_key) as bytes
        """
        try:
            # Load public key
            with open(public_path, 'rb') as f:
                public_key = f.read()
            
            # Load private key
            with open(private_path, 'rb') as f:
                private_key = f.read()
            
            logger.info(f"Loaded keypair from {public_path} and {private_path}")
            return public_key, private_key
            
        except Exception as e:
            logger.error(f"Failed to load keypair: {e}")
            raise
    
    def encapsulate(self, public_key: bytes) -> Tuple[bytes, bytes]:
        """
        Encapsulate a shared secret using the public key
        
        This generates a random shared secret and encrypts it with the public key.
        
        Args:
            public_key: Kyber public key
            
        Returns:
            Tuple of (ciphertext, shared_secret)
            - ciphertext: Encapsulated key (to be stored/transmitted)
            - shared_secret: The actual key to use for encryption (ephemeral)
        """
        try:
            if oqs is None:
                raise RuntimeError("liboqs-python is not available")
                
            # Create a new KEM instance for encapsulation
            kem = oqs.KeyEncapsulation(self.variant)
            
            # Encapsulate: generates random shared_secret and encrypts it
            ciphertext, shared_secret = kem.encap_secret(public_key)
            
            logger.info(f"Encapsulated shared secret (ciphertext: {len(ciphertext)} bytes, secret: {len(shared_secret)} bytes)")
            return ciphertext, shared_secret
            
        except Exception as e:
            logger.error(f"Failed to encapsulate: {e}")
            raise
    
    def decapsulate(self, ciphertext: bytes, private_key: bytes) -> bytes:
        """
        Decapsulate (decrypt) the shared secret using the private key
        
        Args:
            ciphertext: Encapsulated key (KEM ciphertext)
            private_key: Kyber private key
            
        Returns:
            shared_secret: The decrypted shared secret
        """
        try:
            if oqs is None:
                raise RuntimeError("liboqs-python is not available")
                
            # Create a new KEM instance for decapsulation with the private key provided
            kem = oqs.KeyEncapsulation(self.variant, secret_key=private_key)
            
            # Decapsulate: decrypt the shared_secret from ciphertext
            shared_secret = kem.decap_secret(ciphertext)
            
            logger.info(f"Decapsulated shared secret ({len(shared_secret)} bytes)")
            return shared_secret
            
        except Exception as e:
            logger.error(f"Failed to decapsulate: {e}")
            raise
    
    @staticmethod
    def is_available() -> bool:
        """Check if Kyber implementation is available"""
        return LIBOQS_AVAILABLE
    
    @staticmethod
    def get_supported_variants() -> list:
        """Get list of supported Kyber variants"""
        if not LIBOQS_AVAILABLE:
            return []
        
        try:
            if oqs is None:
                return []
            return [alg for alg in oqs.get_enabled_kem_mechanisms() 
                   if 'Kyber' in alg]
        except:
            return ["Kyber512", "Kyber768", "Kyber1024"]


# Helper functions for base64 encoding (useful for JSON storage)
def encode_b64(data: bytes) -> str:
    """Encode bytes to base64 string"""
    return base64.b64encode(data).decode('utf-8')


def decode_b64(data: str) -> bytes:
    """Decode base64 string to bytes"""
    return base64.b64decode(data.encode('utf-8'))



