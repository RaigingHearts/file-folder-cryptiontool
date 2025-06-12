# file-folder-cryptiontool\crypt_text.py

# モジュール識別子: crypt_text.py # コピーペースト作業での識別用。除去しないこと

"""
テキスト文章の暗号化・復号化の処理ロジックを提供するモジュールスクリプト。
パスワードベース、AESキーファイルベース、RSA公開鍵/秘密鍵ベースの暗号化方式をサポートする。
汎用性：中 (暗号化処理特化) / モジュールタイプ：単体モジュール

利用したいPythonスクリプトへインポートして利用可能:
"import crypt_text"

メソッド構成:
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
import crypt_handler
# modules.loggerconfig から log_message を直接取得
# crypt_handler は独立したモジュールとして機能するため、loggerconfig への依存も明確にする
from modules import logmessages, notifications

log_message = logmessages._get_logmessages_log_handling() # log_message関数を直接利用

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
        key = crypt_handler.derive_key(password, salt)
        
        nonce, encrypted_data = crypt_handler._encrypt_aes_gcm(data_bytes, key)
        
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
        
        key = crypt_handler.derive_key(password, salt)
        
        decrypted_data = crypt_handler._decrypt_aes_gcm(encrypted_data_with_nonce, key)
        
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
        nonce, encrypted_data = crypt_handler._encrypt_aes_gcm(data_bytes, aes_key)
        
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

        decrypted_data = crypt_handler._decrypt_aes_gcm(encrypted_bytes, aes_key)
        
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
        aes_key = crypt_handler.generate_aes_key()
        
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
        nonce, encrypted_data = crypt_handler._encrypt_aes_gcm(data_bytes, aes_key)
        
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
        decrypted_text_bytes = crypt_handler._decrypt_aes_gcm(nonce + encrypted_data, decrypted_aes_key)
        
        result = decrypted_text_bytes.decode('utf-8')
        log_message('info', "テキストがRSA秘密鍵で復号化されました (ハイブリッド方式)。")
        return result
    except Exception as e:
        log_message('error', f"テキストのRSA秘密鍵復号化に失敗しました: {e}", exc_info=True)
        raise ValueError(f"テキストの復号化に失敗しました。秘密鍵が正しくないか、データが破損しています。詳細: {e}") from e
