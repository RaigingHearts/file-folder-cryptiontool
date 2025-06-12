# file-folder-cryptiontool\modules\crypt_handler.py

# モジュール識別子: crypt_handler.py # コピーペースト作業での識別用。除去しないこと

"""
ファイルおよびテキストの暗号化・復号化のコアロジックを提供するモジュールスクリプト。
パスワードベース、AESキーファイルベース、RSA公開鍵/秘密鍵ベースの暗号化方式をサポートする。
汎用性：中 (暗号化処理特化) / モジュールタイプ：単体モジュール

利用したいPythonスクリプトへインポートして利用可能:
"import crypt_handler"

メソッド構成:
├── "ディレクトリ内のすべてのファイルパスを取得する"
│   └── "def get_files_in_directory(directory):"
├── "パスワードからキーを導出する (PBKDF2HMAC)"
│   └── "def derive_key(password, salt):"
├── "ファイルをパスワードで暗号化する (AESGCM)"
│   └── "def encrypt_file_with_password(file_path, password):"
├── "ファイルをパスワードで復号化する (AESGCM)"
│   └── "def decrypt_file_with_password(file_path, password):"
├── "AESキーを生成する"
│   └── "def generate_aes_key() -> bytes:"
├── "AESキーをファイルに保存する"
│   └── "def save_aes_key_to_file(key: bytes, file_path: str):"
├── "AESキーをファイルから読み込む"
│   └── "def load_aes_key_from_file(file_path: str) -> bytes:"
├── "ファイルをAESキーで暗号化する (AESGCM)"
│   └── "def encrypt_file_with_aes_key(file_path: str, aes_key: bytes):"
├── "ファイルをAESキーで復号化する (AESGCM)"
│   └── "def decrypt_file_with_aes_key(file_path: str, aes_key: bytes):"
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
├── "テキストデータをパスワードで暗号化する"
│   └── "def encrypt_text_with_password(text_data: str, password: str) -> str:"
├── "パスワードで暗号化されたテキストデータを復号化する"
│   └── "def decrypt_text_with_password(encrypted_text_b64: str, password: str) -> str:"
├── "テキストデータをAESキーで暗号化する"
│   └── "def encrypt_text_with_aes_key(text_data: str, aes_key: bytes) -> str:"
├── "AESキーで暗号化されたテキストデータを復号化する"
│   └── "def decrypt_text_with_aes_key(encrypted_text_b64: str, aes_key: bytes) -> str:"
├── "テキストデータをRSA公開鍵で暗号化する (ハイブリッド方式)"
│   └── "def encrypt_text_with_public_key(text_data: str, public_key) -> str:"
├── "RSA秘密鍵で暗号化されたテキストデータを復号化する (ハイブリッド方式)"
│   └── "def decrypt_text_with_private_key(encrypted_text_b64: str, private_key) -> str:"
コピペ編集用罫線 '━┃┏┓┛┗┣┳┫┻╋' '─│┌┐┘└├┬┤┴┼'
"""
from __future__ import annotations

import base64
import json  # ハイブリッド暗号化でメタデータを保存するために使用
import os
import sys  # sysモジュールの追加

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# プロジェクトルートをsys.pathに追加してappconfigとmodulesをインポート可能にする
if getattr(sys, 'frozen', False):
    project_root = os.path.dirname(sys.executable)
else:
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

if project_root not in sys.path:
    sys.path.insert(0, project_root)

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

# --- ファイル/フォルダ操作関連 ---
def get_files_in_directory(directory: str) -> list[str]:
    """
    ディレクトリ内のすべてのファイルパスを取得する。

    Args:
        directory (str): 検索対象のディレクトリパス。

    Returns:
        list[str]: ディレクトリ内のすべてのファイルパスのリスト。
    """
    file_list = []
    for root, _, files in os.walk(directory):
        for file in files:
            file_list.append(os.path.join(root, file))
    log_message('debug', f"ディレクトリ '{directory}' から {len(file_list)} 個のファイルを取得しました。")
    return file_list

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

def encrypt_file_with_password(file_path: str, password: str):
    """
    ファイルをパスワードで暗号化する (AESGCMを使用)。
    元のファイルは上書きされる。

    Args:
        file_path (str): 暗号化するファイルのパス。
        password (str): 暗号化に使用するパスワード。
    """
    log_message('info', f"ファイル '{file_path}' のパスワード暗号化を開始します。")
    try:
        with open(file_path, 'rb') as f:
            data = f.read()

        salt = os.urandom(16) # 128-bit salt
        key = derive_key(password, salt)

        nonce, encrypted_data = _encrypt_aes_gcm(data, key)

        with open(file_path, 'wb') as f:
            f.write(salt + nonce + encrypted_data)
        log_message('info', f"ファイル '{file_path}' がパスワードで暗号化されました。")
    except Exception as e:
        log_message('error', f"ファイル '{file_path}' のパスワード暗号化に失敗しました: {e}", exc_info=True)
        raise # GUIにエラーを伝えるために再raise

def decrypt_file_with_password(file_path: str, password: str):
    """
    ファイルをパスワードで復号化する (AESGCMを使用)。
    元のファイルは上書きされる。

    Args:
        file_path (str): 復号化するファイルのパス。
        password (str): 復号化に使用するパスワード。
    """
    log_message('info', f"ファイル '{file_path}' のパスワード復号化を開始します。")
    try:
       with open(file_path, 'rb') as f:
        data = f.read()
    
        if len(data) < 28: # salt (16) + nonce (12)
            raise ValueError("ファイルサイズが小さすぎます。不正な暗号化ファイルかもしれません。")

        salt = data[:16]
        encrypted_data_with_nonce = data[16:] # nonceとencrypted_dataを結合したまま渡す
        
        key = derive_key(password, salt)
        
        decrypted_data = _decrypt_aes_gcm(encrypted_data_with_nonce, key)
    
        with open(file_path, 'wb') as f:
            f.write(decrypted_data)
        log_message('info', f"ファイル '{file_path}' がパスワードで復号化されました。")
    except Exception as e:
        log_message('error', f"ファイル '{file_path}' のパスワード復号化に失敗しました: {e}", exc_info=True)
        raise ValueError(f"ファイルの復号化に失敗しました。パスワードが正しくないか、データが破損しています。詳細: {e}") from e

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

def encrypt_file_with_aes_key(file_path: str, aes_key: bytes):
    """
    ファイルをAESキーで暗号化する (AESGCMを使用)。
    元のファイルは上書きされる。

    Args:
        file_path (str): 暗号化するファイルのパス。
        aes_key (bytes): 暗号化に使用するAESキー。
    """
    log_message('info', f"ファイル '{file_path}' のAESキー暗号化を開始します。")
    try:
        with open(file_path, 'rb') as f:
            data = f.read()
        
        nonce, encrypted_data = _encrypt_aes_gcm(data, aes_key)
        
        with open(file_path, 'wb') as f:
            f.write(nonce + encrypted_data) # AESキーファイル方式ではソルトは不要
        log_message('info', f"ファイル '{file_path}' がAESキーで暗号化されました。")
    except Exception as e:
        log_message('error', f"ファイル '{file_path}' のAESキー暗号化に失敗しました: {e}", exc_info=True)
        raise

def decrypt_file_with_aes_key(file_path: str, aes_key: bytes):
    """
    ファイルをAESキーで復号化する (AESGCMを使用)。
    元のファイルは上書きされる。

    Args:
        file_path (str): 復号化するファイルのパス。
        aes_key (bytes): 復号化に使用するAESキー。
    """
    log_message('info', f"ファイル '{file_path}' のAESキー復号化を開始します。")
    try:
        with open(file_path, 'rb') as f:
            data = f.read()
        
        if len(data) < 12: # nonce (12)
            raise ValueError("ファイルサイズが小さすぎます。不正な暗号化ファイルかもしれません。")

        decrypted_data = _decrypt_aes_gcm(data, aes_key)
        
        with open(file_path, 'wb') as f:
            f.write(decrypted_data)
        log_message('info', f"ファイル '{file_path}' がAESキーで復号化されました。")
    except Exception as e:
        log_message('error', f"ファイル '{file_path}' のAESキー復号化に失敗しました: {e}", exc_info=True)
        raise ValueError(f"ファイルの復号化に失敗しました。AESキーが正しくないか、データが破損しています。詳細: {e}") from e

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

# --- テキストデータの暗号化/復号化 ---

def encrypt_text_with_password(text_data: str, password: str) -> str:
    """
    テキストデータをパスワードで暗号化する。

    Args:
        text_data (str): 暗号化するテキスト。
        password (str): 暗号化に使用するパスワード。

    Returns:
        str: Base64エンコードされた暗号化済みテキスト。
    """
    log_message('info', "テキストのパスワード暗号化を開始します。")
    try:
        data_bytes = text_data.encode('utf-8')
        salt = os.urandom(16)
        key = derive_key(password, salt)
        
        nonce, encrypted_data = _encrypt_aes_gcm(data_bytes, key)
        
        # salt, nonce, encrypted_data を結合してbase64エンコードして返す
        result = base64.b64encode(salt + nonce + encrypted_data).decode('utf-8')
        log_message('info', "テキストがパスワードで暗号化されました。")
        return result
    except Exception as e:
        log_message('error', f"テキストのパスワード暗号化に失敗しました: {e}", exc_info=True)
        raise

def decrypt_text_with_password(encrypted_text_b64: str, password: str) -> str:
    """
    パスワードで暗号化されたテキストデータを復号化する。

    Args:
        encrypted_text_b64 (str): Base64エンコードされた暗号化済みテキスト。
        password (str): 復号化に使用するパスワード。

    Returns:
        str: 復号化されたテキスト。
    """
    log_message('info', "テキストのパスワード復号化を開始します。")
    try:
        encrypted_bytes = base64.b64decode(encrypted_text_b64.encode('utf-8'))
        
        if len(encrypted_bytes) < 28: # salt (16) + nonce (12)
            raise ValueError("入力データサイズが小さすぎます。不正な暗号化データかもしれません。")

        salt = encrypted_bytes[:16]
        encrypted_data_with_nonce = encrypted_bytes[16:]
        
        key = derive_key(password, salt)
        
        decrypted_data = _decrypt_aes_gcm(encrypted_data_with_nonce, key)
        
        result = decrypted_data.decode('utf-8')
        log_message('info', "テキストがパスワードで復号化されました。")
        return result
    except Exception as e:
        log_message('error', f"テキストのパスワード復号化に失敗しました: {e}", exc_info=True)
        raise ValueError(f"テキストの復号化に失敗しました。パスワードが正しくないか、データが破損しています。詳細: {e}") from e

def encrypt_text_with_aes_key(text_data: str, aes_key: bytes) -> str:
    """
    テキストデータをAESキーで暗号化する。

    Args:
        text_data (str): 暗号化するテキスト。
        aes_key (bytes): 暗号化に使用するAESキー。

    Returns:
        str: Base64エンコードされた暗号化済みテキスト。
    """
    log_message('info', "テキストのAESキー暗号化を開始します。")
    try:
        data_bytes = text_data.encode('utf-8')
        nonce, encrypted_data = _encrypt_aes_gcm(data_bytes, aes_key)
        
        result = base64.b64encode(nonce + encrypted_data).decode('utf-8')
        log_message('info', "テキストがAESキーで暗号化されました。")
        return result
    except Exception as e:
        log_message('error', f"テキストのAESキー暗号化に失敗しました: {e}", exc_info=True)
        raise

def decrypt_text_with_aes_key(encrypted_text_b64: str, aes_key: bytes) -> str:
    """
    AESキーで暗号化されたテキストデータを復号化する。

    Args:
        encrypted_text_b64 (str): Base64エンコードされた暗号化済みテキスト。
        aes_key (bytes): 復号化に使用するAESキー。

    Returns:
        str: 復号化されたテキスト。
    """
    log_message('info', "テキストのAESキー復号化を開始します。")
    try:
        encrypted_bytes = base64.b64decode(encrypted_text_b64.encode('utf-8'))
        
        if len(encrypted_bytes) < 12: # nonce (12)
            raise ValueError("入力データサイズが小さすぎます。不正な暗号化データかもしれません。")

        decrypted_data = _decrypt_aes_gcm(encrypted_bytes, aes_key)
        
        result = decrypted_data.decode('utf-8')
        log_message('info', "テキストがAESキーで復号化されました。")
        return result
    except Exception as e:
        log_message('error', f"テキストのAESキー復号化に失敗しました: {e}", exc_info=True)
        raise ValueError(f"テキストの復号化に失敗しました。AESキーが正しくないか、データが破損しています。詳細: {e}") from e

def encrypt_text_with_public_key(text_data: str, public_key: rsa.RSAPublicKey) -> str:
    """
    テキストデータをRSA公開鍵で暗号化する (ハイブリッド方式: AESキーをRSAで暗号化)。

    Args:
        text_data (str): 暗号化するテキスト。
        public_key (rsa.RSAPublicKey): 暗号化に使用するRSA公開鍵。

    Returns:
        str: Base64エンコードされた暗号化済みテキスト (AESキーと暗号化データを含むJSON形式)。
    """
    log_message('info', "テキストのRSA公開鍵暗号化を開始します (ハイブリッド方式)。")
    try:
        # 1. ランダムなAESキーを生成
        aes_key = generate_aes_key()
        
        # 2. AESキーをRSA公開鍵で暗号化
        encrypted_aes_key = public_key.encrypt(
            aes_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        
        # 3. テキストデータを生成したAESキーで暗号化
        data_bytes = text_data.encode('utf-8')
        nonce, encrypted_data = _encrypt_aes_gcm(data_bytes, aes_key)
        
        # 4. 暗号化されたAESキー、nonce、暗号化データをJSON形式で結合し、Base64エンコード
        hybrid_data = {
            "encrypted_aes_key": base64.b64encode(encrypted_aes_key).decode('utf-8'),
            "nonce": base64.b64encode(nonce).decode('utf-8'),
            "encrypted_data": base64.b64encode(encrypted_data).decode('utf-8')
        }
        result = base64.b64encode(json.dumps(hybrid_data).encode('utf-8')).decode('utf-8')
        log_message('info', "テキストがRSA公開鍵で暗号化されました (ハイブリッド方式)。")
        return result
    except Exception as e:
        log_message('error', f"テキストのRSA公開鍵暗号化に失敗しました: {e}", exc_info=True)
        raise

def decrypt_text_with_private_key(encrypted_text_b64: str, private_key: rsa.RSAPrivateKey) -> str:
    """
    RSA秘密鍵で暗号化されたテキストデータを復号化する (ハイブリッド方式)。

    Args:
        encrypted_text_b64 (str): Base64エンコードされた暗号化済みテキスト。
        private_key (rsa.RSAPrivateKey): 復号化に使用するRSA秘密鍵。

    Returns:
        str: 復号化されたテキスト。
    """
    log_message('info', "テキストのRSA秘密鍵復号化を開始します (ハイブリッド方式)。")
    try:
        # 1. Base64デコードし、JSONをパース
        hybrid_data_json = base64.b64decode(encrypted_text_b64.encode('utf-8')).decode('utf-8')
        hybrid_data = json.loads(hybrid_data_json)
        
        encrypted_aes_key = base64.b64decode(hybrid_data["encrypted_aes_key"].encode('utf-8'))
        nonce = base64.b64decode(hybrid_data["nonce"].encode('utf-8'))
        encrypted_data = base64.b64decode(hybrid_data["encrypted_data"].encode('utf-8'))
        
        # 2. RSA秘密鍵でAESキーを復号化
        decrypted_aes_key = private_key.decrypt(
            encrypted_aes_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        
        # 3. 復号化されたAESキーでテキストデータを復号化
        decrypted_text_bytes = _decrypt_aes_gcm(nonce + encrypted_data, decrypted_aes_key)
        
        result = decrypted_text_bytes.decode('utf-8')
        log_message('info', "テキストがRSA秘密鍵で復号化されました (ハイブリッド方式)。")
        return result
    except Exception as e:
        log_message('error', f"テキストのRSA秘密鍵復号化に失敗しました: {e}", exc_info=True)
        raise ValueError(f"テキストの復号化に失敗しました。秘密鍵が正しくないか、データが破損しています。詳細: {e}") from e
