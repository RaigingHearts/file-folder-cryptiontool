# file-folder-cryptiontool\crypt_filefolder.py

# モジュール識別子: crypt_filefolder.py # コピーペースト作業での識別用。除去しないこと

"""
ファイルの暗号化・復号化の処理ロジックを提供するモジュールスクリプト。
パスワードベース、AESキーファイルベース、RSA公開鍵/秘密鍵ベースの暗号化方式をサポートする。
汎用性：中 (暗号化処理特化) / モジュールタイプ：単体モジュール

利用したいPythonスクリプトへインポートして利用可能:
"import crypt_filefolder"

メソッド構成:
├── "ファイルをパスワードで暗号化する (AESGCM)"
│   └── "def encrypt_file_with_password(file_path, password):"
├── "ファイルをパスワードで復号化する (AESGCM)"
│   └── "def decrypt_file_with_password(file_path, password):"
├── "ファイルをAESキーで暗号化する (AESGCM)"
│   └── "def encrypt_file_with_aes_key(file_path: str, aes_key: bytes):"
├── "ファイルをAESキーで復号化する (AESGCM)"
│   └── "def decrypt_file_with_aes_key(file_path: str, aes_key: bytes):"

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
import crypt_handler
# modules.loggerconfig から log_message を直接取得
# crypt_handler は独立したモジュールとして機能するため、loggerconfig への依存も明確にする
from modules import logmessages, notifications

log_message = logmessages._get_logmessages_log_handling() # log_message関数を直接利用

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
        key = crypt_handler.derive_key(password, salt)

        # _encrypt_aes_gcmは (nonce, encrypted_data + tag) を返す
        nonce, encrypted_data_and_tag = crypt_handler._encrypt_aes_gcm(data, key)

        with open(file_path, 'wb') as f:
            # ソルト、ノンス、暗号化データ+タグを結合して書き込む
            f.write(salt + nonce + encrypted_data_and_tag)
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
        encrypted_data_with_nonce_and_tag = data[16:] # nonce (12) + encrypted_data + tag (16)
        
        key = crypt_handler.derive_key(password, salt)
        
        # _decrypt_aes_gcmは encrypted_data_with_nonce (nonce + encrypted_data + tag) を期待
        decrypted_data = crypt_handler._decrypt_aes_gcm(encrypted_data_with_nonce_and_tag, key)
    
        with open(file_path, 'wb') as f:
            f.write(decrypted_data)
        log_message('info', f"ファイル '{file_path}' がパスワードで復号化されました。")
    except Exception as e:
        log_message('error', f"ファイル '{file_path}' のパスワード復号化に失敗しました: {e}", exc_info=True)
        raise ValueError(f"ファイルの復号化に失敗しました。パスワードが正しくないか、データが破損しています。詳細: {e}") from e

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
        
        nonce, encrypted_data = crypt_handler._encrypt_aes_gcm(data, aes_key)
        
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

        decrypted_data = crypt_handler._decrypt_aes_gcm(data, aes_key)
        
        with open(file_path, 'wb') as f:
            f.write(decrypted_data)
        log_message('info', f"ファイル '{file_path}' がAESキーで復号化されました。")
    except Exception as e:
        log_message('error', f"ファイル '{file_path}' のAESキー復号化に失敗しました: {e}", exc_info=True)
        raise ValueError(f"ファイルの復号化に失敗しました。AESキーが正しくないか、データが破損しています。詳細: {e}") from e
