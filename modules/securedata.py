# file-folder-cryptiontool\modules\securedata.py

# モジュール識別子: securedata.py # コピーペースト作業での識別用。除去しないこと

"""
セキュアデータモジュール。
取り扱うデータにセキュアな要素が必要な場合、このモジュールに渡してセキュアなデータを返す。
文字列の暗号化･復号化を制御するCryptographyライブラリを利用する。
汎用性：中 / モジュールタイプ：ユーティリティモジュール

利用したいPythonスクリプトへインポートして利用可能:
"from modules import securedata"

メソッド構成:
├── "アプリケーションデータの格納ディレクトリが存在するか確認し、なければ作成"
│   └── "def check_appdata_path():"
├── "暗号化キーを生成する"
│   └── "def generate_key() -> bytes:"
├── "暗号化キーをロードする。ファイルが存在しない場合は新しく生成して保存する。"
│   └── "def load_key() -> bytes:"
├── "Fernetオブジェクトを返す"
│   └── "def get_fernet() -> Fernet:"
├── "APIキーを暗号化する"
│   └── "def encrypt_api_key(api_key: str) -> str:"
├── "暗号化されたAPIキーを復号化する"
│   └── "def decrypt_api_key(encrypted_api_key: str) -> str | None:"
コピペ編集用罫線 '━┃┏┓┛┗┣┳┫┻╋' '─│┌┐┘└├┬┤┴┼'
"""

from __future__ import annotations  # Union "|"

import os
import sys

from cryptography.fernet import Fernet, InvalidToken  # InvalidTokenをインポート

# appconfigをインポート（main.pyでsys.pathが設定されていることを前提）
import appconfig
from modules import logmessages


def check_appdata_path() -> bool: # 戻り値を追加
    """
    アプリケーションデータの格納ディレクトリが存在するか確認し、なければ作成する。
    ディレクトリの作成が成功または既に存在する場合はTrue、失敗した場合はFalseを返す。
    """
    log_message = logmessages._get_logmessages_log_handling()
    # Appdataフォルダが存在しない場合は作成
    if not os.path.exists(appconfig.APPDATA_DIRPATH):
        try:
            os.makedirs(appconfig.APPDATA_DIRPATH)
            log_message('info', f"{appconfig.APPDATA_DIRNAME} を作成しました。")
            return True
        except OSError as e:
            log_message('error', f"アプリケーションデータディレクトリ '{appconfig.APPDATA_DIRNAME}' の作成中にエラーが発生しました: {e}", exc_info=True)
            return False # 作成失敗時はFalseを返す
    else:
        # log_message('info', f"{appconfig.APPDATA_DIRNAME} はすでに存在します。") # テストの期待値と合わせるため、このログは除去
        return True # 既に存在する場合はTrueを返す

def generate_key() -> bytes:
    """
    Fernet暗号化のためのキーを生成する。
    このキーファイルはGitリポジトリからの除外設定を忘れないように。
    """
    log_message = logmessages._get_logmessages_log_handling()
    key = Fernet.generate_key()
    
    # Appdataディレクトリの存在を確認・作成し、失敗した場合はキーの保存も諦める
    if not check_appdata_path():
        # log_message('error', "Appdataディレクトリが存在しないため、キーを保存できませんでした。") # 必要に応じてログ追加
        return key # ディレクトリ作成に失敗した場合でも、生成したキー自体は返す

    try:
        with open(appconfig.ENCRYPTIONKEY_FILEPATH, 'wb') as key_file:
            key_file.write(key)
        log_message('info', f"新しい暗号化キーが '{appconfig.ENCRYPTIONKEY_FILENAME}' に生成され、保存されました。")
        log_message('warning', f"'{appconfig.ENCRYPTIONKEY_FILENAME}' は機密情報です。取り扱いには十分留意してください。")
        return key
    except IOError as e:
        log_message('error', f"暗号化キーの生成と保存中にエラーが発生しました: {e}", exc_info=True)
        return key # 保存に失敗してもキー自体は返す

def load_key() -> bytes:
    """
    暗号化キーをロードする。ファイルが存在しない場合は新しく生成して保存する。
    """
    log_message = logmessages._get_logmessages_log_handling()
    
    # Appdataディレクトリの存在を確認・作成
    if not check_appdata_path():
        log_message('error', "Appdataディレクトリが存在しないため、キーのロードまたは生成ができませんでした。新しいキーを生成します。")
        return generate_key() # ディレクトリ作成に失敗しても、新しいキー生成を試みる

    if os.path.exists(appconfig.ENCRYPTIONKEY_FILEPATH):
        try:
            with open(appconfig.ENCRYPTIONKEY_FILEPATH, 'rb') as key_file:
                key = key_file.read()
            log_message('info', f"暗号化キーが '{appconfig.ENCRYPTIONKEY_FILENAME}' から読み込まれました。")
            return key
        except IOError as e:
            log_message('error', f"暗号化キーの読み込み中にエラーが発生しました: {e}", exc_info=True)
            # エラー発生時は新しいキーを生成して続行
            log_message('warning', "既存のキーファイルの読み込みに失敗したため、新しい暗号化キーを生成します。")
            return generate_key()
    else:
        log_message('info', f"暗号化キーファイル '{appconfig.ENCRYPTIONKEY_FILENAME}' が見つかりません。新しいキーを生成します。")
        return generate_key()

def get_fernet() -> Fernet:
    """
    Fernetオブジェクトを返す。
    キーのロードに失敗した場合、ValueErrorを発生させる可能性があるため、呼び出し元で処理が必要。
    """
    key = load_key()
    if not key: # load_keyが空のbytesを返す可能性がある場合への対応（現状 Fernet.generate_key() は空を返さない）
        log_message = logmessages._get_logmessages_log_handling()
        log_message('error', "Fernetキーのロードに失敗しました。")
        raise ValueError("Fernetキーが利用できません。")
    return Fernet(key)

def encrypt_api_key(api_key: str) -> str:
    """
    APIキーを暗号化する。

    Args:
        api_key (str): 暗号化するAPIキー。

    Returns:
        str: 暗号化されたAPIキー (Base64エンコードされた文字列)。
             暗号化失敗時は空文字列を返す。
    """
    log_message = logmessages._get_logmessages_log_handling()
    try:
        f = get_fernet()
        encrypted_bytes = f.encrypt(api_key.encode('utf-8'))
        log_message('info', "APIキーが暗号化されました。")
        return encrypted_bytes.decode('utf-8')
    except Exception as e: # Fernetキーのロード失敗などを含む
        log_message('error', f"APIキーの暗号化に失敗しました: {e}", exc_info=True)
        return "" # 暗号化失敗時は空文字列を返す

def decrypt_api_key(encrypted_api_key: str) -> str | None:
    """
    暗号化されたAPIキーを復号化する。

    Args:
        encrypted_api_key (str): 復号化する暗号化されたAPIキー (Base64エンコードされた文字列)。

    Returns:
        str | None: 復号化されたAPIキー。復号化失敗時はNoneを返す。
    """
    log_message = logmessages._get_logmessages_log_handling()
    try:
        f = get_fernet()
        decrypted_bytes = f.decrypt(encrypted_api_key.encode('utf-8'))
        log_message('info', "APIキーが復号化されました。")
        return decrypted_bytes.decode('utf-8')
    except InvalidToken as e: # InvalidTokenを個別に捕捉
        log_message('error', f"APIキーの復号化に失敗しました: 無効なトークンです。{e}", exc_info=True)
        return None # 復号化失敗時はNoneを返す
    except Exception as e: # その他のエラー
        log_message('error', f"APIキーの復号化に失敗しました: {e}", exc_info=True)
        return None # 復号化失敗時はNoneを返す
