# test_crypto.py
import os

import pytest
from cryptography.fernet import Fernet
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# --- cryptography の基本的な動作テスト ---

def test_fernet_encryption_decryption():
    """Fernetを使用した基本的な暗号化・復号化のテスト"""
    key = Fernet.generate_key()
    f = Fernet(key)
    message = b"my secret data"
    encrypted_message = f.encrypt(message)
    decrypted_message = f.decrypt(encrypted_message)
    assert message == decrypted_message
    print(f"\nFernet Test Passed: Original: {message}, Decrypted: {decrypted_message}")

def test_pbkdf2_key_derivation():
    """PBKDF2HMACを使用したキー導出のテスト"""
    password = b"my_password"
    salt = os.urandom(16)
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
        backend=default_backend()
    )
    key = kdf.derive(password)
    assert isinstance(key, bytes)
    assert len(key) == 32
    print(f"\nPBKDF2HMAC Key Derivation Test Passed: Key length {len(key)}")

# --- Pylanceエラーの原因となった型インポートのテスト (念のため) ---
# このテスト自体は実行時にPylanceエラーを解決しないが、
# モジュールがインポート可能かを確認する意味がある
def test_asymmetric_types_import():
    """cryptography.hazmat.primitives.asymmetric.types がインポート可能かテスト"""
    try:
        from cryptography.hazmat.primitives.asymmetric.types import (
            PrivateKeyTypes, PublicKeyTypes)
        assert 'PrivateKeyTypes' in locals()
        assert 'PublicKeyTypes' in locals()
        print("\ncryptography.hazmat.primitives.asymmetric.types imported successfully.")
    except ImportError as e:
        pytest.fail(f"Failed to import asymmetric.types: {e}")

# --- tox の動作確認用のシンプルなテスト ---
def test_tox_is_working():
    """toxが正しくpytestを実行できているか確認するシンプルなテスト"""
    assert True
    print("\ntox is executing pytest successfully.")
