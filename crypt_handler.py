# file-folder-cryptiontool\crypt_handler.py

# モジュール識別子: crypt_handler.py # コピーペースト作業での識別用。除去しないこと

"""
ファイルおよびテキストの暗号化・復号化のコアロジックを提供するモジュールスクリプト。
パスワードベース、AESキーファイルベース、RSA公開鍵/秘密鍵ベースの暗号化方式をサポートする。
汎用性：中 (暗号化処理特化) / モジュールタイプ：単体モジュール

メソッド構成:
├── "バイトデータをAES-GCMで暗号化する (内部ヘルパー)"
│   └── "def _encrypt_aes_gcm(data, key):"
├── "バイトデータをAES-GCMで復号化する (内部ヘルパー)"
│   └── "def _decrypt_aes_gcm(encrypted_data_with_nonce, key):"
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

import base64
import os
import sys  # sysモジュールの追加

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.serialization import (
    BestAvailableEncryption, NoEncryption
)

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

log_message = logmessages._get_logmessages_log_handling()  # log_message関数を直接利用


# --- 共通ヘルパー関数 ---

def _encrypt_aes_gcm(data: bytes, key: bytes) -> tuple[bytes, bytes]:
    """
    バイトデータをAES-GCMモードで暗号化する内部ヘルパー関数。

    Args:
        data (bytes): 暗号化するデータ。
        key (bytes): AESキー (256ビット)。

    Returns:
        tuple[bytes, bytes]: ノンスと暗号化されたデータ (認証タグを含む)。
    """
    if len(key) != 32:
        log_message(
            'error',
            "AESキーのサイズが不正です。256ビットである必要があります。"
        )
        raise ValueError(
            "AESキーのサイズが不正です。256ビットである必要があります。"
        )

    nonce = os.urandom(12)  # GCMでは12バイトが推奨

    cipher = Cipher(
        algorithms.AES(key),
        modes.GCM(nonce),
        backend=default_backend()
    )

    encryptor = cipher.encryptor()

    encrypted_data = encryptor.update(data) + encryptor.finalize()

    # 暗号化データに認証タグを結合して返す
    return nonce, encrypted_data + encryptor.tag


def _decrypt_aes_gcm(encrypted_data_with_nonce: bytes, key: bytes) -> bytes:
    """
    バイトデータをAES-GCMモードで復号化する内部ヘルパー関数。

    Args:
        encrypted_data_with_nonce (bytes): ノンスと暗号化されたデータ (認証タグを含む)。
        key (bytes): AESキー (256ビット)。

    Returns:
        bytes: 復号化されたデータ。

    Raises:
        ValueError: データの長さが不正な場合、または認証に失敗した場合。
    """
    if len(key) != 32:
        log_message(
            'error',
            "AESキーのサイズが不正です。256ビットである必要があります。"
        )
        raise ValueError(
            "AESキーのサイズが不正です。256ビットである必要があります。"
        )

    # ノンス12バイト + 認証タグ16バイト
    if len(encrypted_data_with_nonce) < 12 + 16:
        log_message(
            'error',
            "暗号化されたデータの長さが不正です。ノンスとタグが含まれていません。"
        )
        raise ValueError(
            "暗号化されたデータの長さが不正です。ノンスとタグが含まれていません。"
        )

    nonce = encrypted_data_with_nonce[:12]
    encrypted_data = encrypted_data_with_nonce[12:-16]
    tag = encrypted_data_with_nonce[-16:]

    # 復号化時にはノンスと認証タグをGCMモードに渡す
    cipher = Cipher(
        algorithms.AES(key),
        modes.GCM(nonce, tag),
        backend=default_backend()
    )

    decryptor = cipher.decryptor()

    try:
        # finalize() の実行時に認証タグが検証される
        decrypted_data = (
            decryptor.update(encrypted_data) + decryptor.finalize()
        )

        log_message(
            'info',
            "バイトデータをAES-GCMモードで復号化しました。"
        )

        return decrypted_data

    except InvalidTag as e:
        log_message(
            'error',
            f"AES-GCM復号化中の認証に失敗しました: {e} (無効なタグ)",
            exc_info=True
        )
        raise ValueError(
            "データの復号化に失敗しました。認証に失敗したか、キーが間違っています。"
        ) from e

    except Exception as e:
        log_message(
            'error',
            f"AES-GCM復号化中に予期せぬエラーが発生しました: {e}",
            exc_info=True
        )
        raise ValueError(
            f"データの復号化に失敗しました。認証に失敗したか、キーが間違っています。詳細: {e}"
        ) from e


# --- パスワードベースの暗号化/復号化 ---

def derive_key(password: str, salt: bytes) -> bytes:
    """
    パスワードとソルトから鍵を導出する。

    Args:
        password (str): ユーザーのパスワード。
        salt (bytes): ランダムなソルト。

    Returns:
        bytes: 導出された鍵。
    """
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,  # 256-bit key
        salt=salt,
        iterations=100000,
        backend=default_backend()
    )

    key = kdf.derive(password.encode('utf-8'))
    return key


# --- AESキーファイルベースの暗号化/復号化 ---

def generate_aes_key() -> bytes:
    """
    新しいAESキー (256ビット) を生成する。

    Returns:
        bytes: 生成されたAESキー。
    """
    key = os.urandom(32)  # 256-bit key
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

    except Exception as e:
        log_message(
            'error',
            f"AESキーの保存に失敗しました: {e}",
            exc_info=True
        )
        raise


def load_aes_key_from_file(file_path: str) -> bytes:
    """
    ファイルからAESキーを読み込む。

    Args:
        file_path (str): キーを読み込むファイルのパス。

    Returns:
        bytes: 読み込まれたAESキー。

    Raises:
        ValueError: キーファイルのサイズが不正な場合。
    """
    try:
        with open(file_path, 'rb') as f:
            key = f.read()

        if len(key) != 32:  # 256-bit key
            raise ValueError(
                "キーファイルのサイズが不正です。256ビットのAESキーが必要です。"
            )

        log_message('info', f"AESキーが '{file_path}' から読み込まれました。")
        return key

    except FileNotFoundError:
        log_message(
            'error',
            f"AESキーファイルが見つかりません: '{file_path}'",
            exc_info=True
        )
        raise

    except ValueError as e:
        log_message(
            'error',
            f"AESキーの読み込み中にエラーが発生しました: {e}",
            exc_info=True
        )
        raise

    except Exception as e:
        log_message(
            'error',
            f"不明なエラーによりAESキーの読み込みに失敗しました: {e}",
            exc_info=True
        )
        raise


# --- RSA公開鍵暗号ベースの暗号化/復号化 (ハイブリッド方式) ---

# RSAは少量データ（例: AESキー）の暗号化に適しているため、
# ファイル暗号化にはAESと組み合わせたハイブリッド方式を採用する。
# テキスト暗号化も同様のハイブリッド方式を推奨する。


def generate_rsa_key_pair() -> tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey]:
    """
    新しいRSA鍵ペアを生成する。

    Returns:
        tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey]: 生成された秘密鍵と公開鍵のペア。
    """
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,  # 2048-bit key size
        backend=default_backend()
    )

    public_key = private_key.public_key()

    log_message('info', "新しいRSA鍵ペアを生成しました。")

    return private_key, public_key


def save_private_key(
    private_key: rsa.RSAPrivateKey,
    file_path: str,
    password: str | None = None
):
    """
    秘密鍵をPEM形式でファイルに保存する。

    Args:
        private_key (rsa.RSAPrivateKey): 保存する秘密鍵オブジェクト。
        file_path (str): 秘密鍵を保存するファイルのパス。
        password (str | None): 秘密鍵を保護するためのパスワード。指定しない場合は保護されない。
    """
    try:
        if password:
            encryption_algorithm = BestAvailableEncryption(
                password.encode('utf-8')
            )
            log_message(
                'info',
                f"秘密鍵が '{file_path}' に保存されました。 (パスワード保護あり)"
            )
        else:
            encryption_algorithm = NoEncryption()
            log_message(
                'info',
                f"秘密鍵が '{file_path}' に保存されました。 (パスワード保護なし)"
            )

        with open(file_path, "wb") as f:
            f.write(
                private_key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=encryption_algorithm
                )
            )

    except Exception as e:
        log_message(
            'error',
            f"秘密鍵の保存に失敗しました: {e}",
            exc_info=True
        )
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
            f.write(
                public_key.public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo
                )
            )

        log_message('info', f"公開鍵が '{file_path}' に保存されました。")

    except Exception as e:
        log_message(
            'error',
            f"公開鍵の保存に失敗しました: {e}",
            exc_info=True
        )
        raise


def load_private_key(
    file_path: str,
    password: str | None = None
) -> rsa.RSAPrivateKey:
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
        return private_key  # type: ignore [return-value]

    except Exception as e:
        log_message(
            'error',
            f"秘密鍵の読み込みに失敗しました: {e}",
            exc_info=True
        )
        raise ValueError(
            f"秘密鍵の読み込みに失敗しました。パスワードが正しくないか、ファイルが破損しています。詳細: {e}"
        ) from e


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
        return public_key  # type: ignore [return-value]

    except Exception as e:
        log_message(
            'error',
            f"公開鍵の読み込みに失敗しました: {e}",
            exc_info=True
        )
        raise ValueError(
            f"公開鍵の読み込みに失敗しました。ファイルが破損しているか、不正な形式です。詳細: {e}"
        ) from e