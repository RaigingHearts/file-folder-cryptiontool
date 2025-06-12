# file-folder-cryptiontool\crypt_handler.py

# モジュール識別子: crypt_handler.py # コピーペースト作業での識別用。除去しないこと

"""
ファイルおよびテキストの暗号化・復号化のコアロジックを提供するモジュールスクリプト。
パスワードベース、AESキーファイルベース、RSA公開鍵/秘密鍵ベースの暗号化方式をサポートする。
汎用性：中 (暗号化処理特化) / モジュールタイプ：単体モジュール

メソッド構成:
├── "パスワードからキーを導出する (PBKDF2HMAC)"
│   └── "def derive_key(password, salt):"
├── "AESキーを生成する"
│   └── "def generate_aes_key() -> bytes:"
├── "AESキーをファイルに保存する"
│   └── "def save_aes_key_to_file(key: bytes, file_path: str):"
├── "AESキーをファイルから読み込む"
│   └── "def load_aes_key_from_file(file_path: str) -> bytes:"
├── "RSA鍵ペアを生成する"
│   └── "def generate_rsa_key_pair() -> tuple[rsa.RSAPrivateNumbers, rsa.RSAPublicNumbers]:"
├── "秘密鍵をファイルに保存する"
│   └── "def save_private_key(private_key, file_path, password=None):"
├── "公開鍵をファイルに保存する"
│   └── "def save_public_key(public_key, file_path):"
├── "秘密鍵をファイルから読み込む"
│   └── "def load_private_key(file_path, password=None):"
├── "公開鍵をファイルから読み込む"
│   └── "def load_public_key(file_path):"
コピペ編集用罫線 '━┃┏┓┛┗┣┳┫┻╋' '─│┌┐┘└├┬┤┴┼'
"""
from __future__ import annotations

import os
import sys  # sysモジュールの追加

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# プロジェクトルートをsys.pathに追加してappconfigとmodulesをインポート可能にする
if getattr(sys, 'frozen', False):
    # 実行ファイルのパスを基準にモジュールを探す（PyInstallerの場合）
    # .exeと同じ階層にmodulesがある場合を想定
    PROJECT_ROOT = os.path.dirname(sys.executable)
else:
    # スクリプトのディレクトリを基準にモジュールを探す
    PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# PROJECT_ROOT がまだ sys.path に追加されていない場合のみ追加
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import appconfig  # appconfigをインポート
# modules.loggerconfig から log_message を直接取得
# crypt_handler は独立したモジュールとして機能するため、loggerconfig への依存も明確にする
from modules import logmessages, notifications

log_message = logmessages._get_logmessages_log_handling() # log_message関数を直接利用

# --- 共通ヘルパー関数 ---
def _encrypt_aes_gcm(data: bytes, key: bytes) -> tuple[bytes, bytes, bytes]:
    """AES-GCMでデータを暗号化するヘルパー関数"""
    aesgcm = AESGCM(key)
    nonce = os.urandom(12) # 96-bit nonce
    encrypted_data = aesgcm.encrypt(nonce, data, None)
    return nonce, encrypted_data

def _decrypt_aes_gcm(encrypted_data_with_nonce: bytes, key: bytes) -> bytes:
    """AES-GCMでデータを復号化するヘルパー関数"""
    nonce = encrypted_data_with_nonce[:12]
    encrypted_data = encrypted_data_with_nonce[12:]
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, encrypted_data, None)

# --- パスワードベースの暗号化/復号化 ---
def derive_key(password: str, salt: bytes) -> bytes:
    """
    パスワードからキーを導出する (PBKDF2HMACを使用)。

    Args:
        password (str): ユーザーが入力したパスワード。
        salt (bytes): ランダムに生成されたソルト。

    Returns:
        bytes: 導出された暗号化キー (32バイト)。
    """
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32, # 256-bit key
        salt=salt,
        iterations=100000,
        backend=default_backend()
    )
    return kdf.derive(password.encode('utf-8'))

# --- AESキーファイルベースの暗号化/復号化 ---
def generate_aes_key() -> bytes:
    """
    AES暗号化のためのランダムなキーを生成する (256-bit)。

    Returns:
        bytes: 生成されたAESキー。
    """
    key = os.urandom(32) # 256-bit key
    log_message('info', "新しいAESキーを生成しました。")
    return key

def save_aes_key_to_file(key: bytes, file_path: str):
    """
    AESキーをファイルに保存する。

    Args:
        key (bytes): 保存するAESキー。
        file_path (str): キーを保存するファイルのパス。
    """
    try:
        with open(file_path, 'wb') as f:
            f.write(key)
        log_message('info', f"AESキーが '{file_path}' に保存されました。")
    except IOError as e:
        log_message('error', f"AESキーの保存に失敗しました: {e}", exc_info=True)
        raise

def load_aes_key_from_file(file_path: str) -> bytes:
    """
    AESキーをファイルから読み込む。

    Args:
        file_path (str): キーを読み込むファイルのパス。

    Returns:
        bytes: 読み込まれたAESキー。
    """
    try:
        with open(file_path, 'rb') as f:
            key = f.read()
        if len(key) != 32: # 256-bit key
            raise ValueError("キーファイルのサイズが不正です。256ビットのAESキーが必要です。")
        log_message('info', f"AESキーが '{file_path}' から読み込まれました。")
        return key
    except IOError as e:
        log_message('error', f"AESキーの読み込みに失敗しました: {e}", exc_info=True)
        raise
    except ValueError as e:
        log_message('error', f"AESキーファイルの形式が不正です: {e}", exc_info=True)
        raise

# --- RSA公開鍵暗号ベースの暗号化/復号化 (ハイブリッド方式) ---
# RSAは少量データ（例: AESキー）の暗号化に適しているため、
# ファイル暗号化にはAESと組み合わせたハイブリッド方式を採用する。
# テキスト暗号化も同様にハイブリッド方式を推奨する。

def generate_rsa_key_pair() -> tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey]:
    """
    RSA鍵ペア (秘密鍵と公開鍵) を生成する。

    Returns:
        tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey]: 生成された秘密鍵と公開鍵のタプル。
    """
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048, # 2048-bit key size
        backend=default_backend()
    )
    public_key = private_key.public_key()
    log_message('info', "新しいRSA鍵ペアを生成しました。")
    return private_key, public_key

def save_private_key(private_key: rsa.RSAPrivateKey, file_path: str, password: str | None = None):
    """
    秘密鍵をPEM形式でファイルに保存する。パスワードで暗号化することも可能。

    Args:
        private_key (rsa.RSAPrivateKey): 保存する秘密鍵オブジェクト。
        file_path (str): 秘密鍵を保存するファイルのパス。
        password (str | None): 秘密鍵を暗号化するためのパスワード。Noneの場合は暗号化しない。
    """
    try:
        encryption_algorithm = serialization.NoEncryption if password is None else \
                               serialization.BestAvailableEncryption(password.encode('utf-8'))
        with open(file_path, "wb") as f:
            f.write(private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=encryption_algorithm
            ))
        log_message('info', f"秘密鍵が '{file_path}' に保存されました。{' (パスワード保護あり)' if password else ''}")
    except Exception as e:
        log_message('error', f"秘密鍵の保存に失敗しました: {e}", exc_info=True)
        raise

def save_public_key(public_key: rsa.RSAPublicKey, file_path: str):
    """
    公開鍵をPEM形式でファイルに保存する。

    Args:
        public_key (rsa.RSAPublicKey): 保存する公開鍵オブジェクト。
        file_path (str): 公開鍵を保存するファイルのパス。
    """
    try:
        with open(file_path, "wb") as f:
            f.write(public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            ))
        log_message('info', f"公開鍵が '{file_path}' に保存されました。")
    except Exception as e:
        log_message('error', f"公開鍵の保存に失敗しました: {e}", exc_info=True)
        raise

def load_private_key(file_path: str, password: str | None = None) -> rsa.RSAPrivateKey:
    """
    PEM形式の秘密鍵をファイルから読み込む。パスワードで保護されている場合はパスワードが必要。

    Args:
        file_path (str): 秘密鍵を読み込むファイルのパス。
        password (str | None): 秘密鍵の復号化パスワード。

    Returns:
        rsa.RSAPrivateKey: 読み込まれた秘密鍵オブジェクト。
    """
    try:
        with open(file_path, "rb") as f:
            private_key = serialization.load_pem_private_key(
                f.read(),
                password=password.encode('utf-8') if password else None,
                backend=default_backend()
            )
        log_message('info', f"秘密鍵が '{file_path}' から読み込まれました。")
        return private_key
    except Exception as e:
        log_message('error', f"秘密鍵の読み込みに失敗しました: {e}", exc_info=True)
        raise ValueError(f"秘密鍵の読み込みに失敗しました。パスワードが正しくないか、ファイルが破損しています。詳細: {e}") from e

def load_public_key(file_path: str) -> rsa.RSAPublicKey:
    """
    PEM形式の公開鍵をファイルから読み込む。

    Args:
        file_path (str): 公開鍵を読み込むファイルのパス。

    Returns:
        rsa.RSAPublicKey: 読み込まれた公開鍵オブジェクト。
    """
    try:
        with open(file_path, "rb") as f:
            public_key = serialization.load_pem_public_key(
                f.read(),
                backend=default_backend()
            )
        log_message('info', f"公開鍵が '{file_path}' から読み込まれました。")
        return public_key
    except Exception as e:
        log_message('error', f"公開鍵の読み込みに失敗しました: {e}", exc_info=True)
        raise ValueError(f"公開鍵の読み込みに失敗しました。ファイルが破損しています。詳細: {e}") from e

