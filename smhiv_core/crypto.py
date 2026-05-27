"""
AES-256-CBC encryption system with PBKDF2
"""

import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding, hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend


class CryptoHandler:
    """Encryption and decryption handler"""
    
    SALT_SIZE = 16
    IV_SIZE = 16
    KEY_SIZE = 32  # 256-bit
    PBKDF2_ITERATIONS = 100_000
    
    @staticmethod
    def derive_key(password: str, salt: bytes) -> bytes:
        """Derive 256-bit key from password"""
        if isinstance(password, str):
            password = password.encode('utf-8')
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=CryptoHandler.KEY_SIZE,
            salt=salt,
            iterations=CryptoHandler.PBKDF2_ITERATIONS,
            backend=default_backend()
        )
        return kdf.derive(password)
    
    @staticmethod
    def encrypt(data: bytes, password: str = None) -> bytes:
        """
        Encrypt data using AES-256-CBC
        Format: salt(16) + iv(16) + ciphertext
        """
        if password is None:
            return data
        
        salt = os.urandom(CryptoHandler.SALT_SIZE)
        iv = os.urandom(CryptoHandler.IV_SIZE)
        key = CryptoHandler.derive_key(password, salt)
        
        # PKCS7 padding
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(data) + padder.finalize()
        
        # Encrypt
        cipher = Cipher(
            algorithms.AES(key),
            modes.CBC(iv),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(padded_data) + encryptor.finalize()
        
        return salt + iv + ciphertext
    
    @staticmethod
    def decrypt(encrypted_data: bytes, password: str = None) -> bytes:
        """
        Decrypt data
        """
        if password is None:
            return encrypted_data
        
        if len(encrypted_data) < CryptoHandler.SALT_SIZE + CryptoHandler.IV_SIZE:
            raise ValueError("Corrupted encrypted data")
        
        salt = encrypted_data[:CryptoHandler.SALT_SIZE]
        iv = encrypted_data[CryptoHandler.SALT_SIZE:CryptoHandler.SALT_SIZE + CryptoHandler.IV_SIZE]
        ciphertext = encrypted_data[CryptoHandler.SALT_SIZE + CryptoHandler.IV_SIZE:]
        
        key = CryptoHandler.derive_key(password, salt)
        
        # Decrypt
        cipher = Cipher(
            algorithms.AES(key),
            modes.CBC(iv),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        padded_data = decryptor.update(ciphertext) + decryptor.finalize()
        
        # Remove padding
        unpadder = padding.PKCS7(128).unpadder()
        data = unpadder.update(padded_data) + unpadder.finalize()
        
        return data
