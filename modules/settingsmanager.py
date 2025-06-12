# file-folder-cryptiontool\modules\settingsmanager.py

# モジュール識別子: settingsmanager.py # コピーペースト作業での識別用。除去しないこと

"""
JSON形式の一般的な設定ファイルを管理するモジュールスクリプト。
設定の保存、読み込み、デフォルト設定の提供を行う。
汎用性：最高 / モジュールタイプ：管理モジュール

利用したいPythonスクリプトへインポートして利用可能:
"from modules import settingsmanager"

メソッド構成:
├── "アプリケーションデータの格納ディレクトリが存在するか確認し、なければ作成"
│   └── "def check_appdata_path():"
├── "設定をJSONファイルに保存する"
│   └── "def save_settings(settings: dict):"
├── "設定をJSONファイルから読み込む。ファイルが存在しない場合はデフォルト設定を返す。"
│   └── "def load_settings() -> dict:"
コピペ編集用罫線 '━┃┏┓┛┗┣┳┫┻╋' '─│┌┐┘└├┬┤┴┼'
"""

from __future__ import annotations

import json
import os
import sys

# appconfigをインポート（main.pyでsys.pathが設定されていることを前提）
import appconfig
from modules import logmessages


def check_appdata_path() -> bool:
    """
    アプリケーションデータの格納ディレクトリが存在するか確認し、なければ作成する。
    成功した場合はTrueを、失敗した場合はFalseを返す。
    """
    log_message = logmessages._get_logmessages_log_handling()
    # Appdataフォルダが存在しない場合は作成
    if not os.path.exists(appconfig.APPDATA_DIRPATH):
        try:
            os.makedirs(appconfig.APPDATA_DIRPATH)
            log_message('info', f"アプリケーションデータディレクトリ '{appconfig.APPDATA_DIRNAME}' を作成しました。")
            return True
        except OSError as e:
            log_message('error', f"アプリケーションデータディレクトリ '{appconfig.APPDATA_DIRNAME}' の作成中にエラーが発生しました: {e}", exc_info=True)
            return False
    else:
        # ディレクトリが存在する場合でもログを出すのは冗長なので、今回は削除。
        # ログメッセージはテスト時に確認するため、機能的には不要。
        # log_message('info', f"アプリケーションデータディレクトリ '{appconfig.APPDATA_DIRNAME}' はすでに存在します。")
        return True

def save_settings(settings: dict):
    """
    設定をJSONファイルに保存する。

    Args:
        settings (dict): 保存する設定データ。
    """
    log_message = logmessages._get_logmessages_log_handling()
    if not check_appdata_path(): # Appdataディレクトリの存在を確認・作成
        log_message('error', "アプリケーションデータディレクトリの作成に失敗したため、設定を保存できません。")
        return
    try:
        with open(appconfig.SETTINGS_FILEPATH, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=4, ensure_ascii=False)
        log_message('info', f"設定が '{appconfig.SETTINGS_FILENAME}' に保存されました。")
    except IOError as e:
        log_message('error', f"設定ファイルの保存中にエラーが発生しました: {e}", exc_info=True)

def load_settings() -> dict:
    """
    設定をJSONファイルから読み込む。ファイルが存在しない場合はデフォルト設定を返す。

    Returns:
        dict: 読み込まれた設定データ、またはデフォルト設定。
    """
    log_message = logmessages._get_logmessages_log_handling()
    if not check_appdata_path(): # Appdataディレクトリの存在を確認・作成
        log_message('error', "アプリケーションデータディレクトリの作成に失敗したため、設定を読み込めません。デフォルト設定をロードします。")
        return appconfig.DEFAULT_SETTINGS.copy() # エラー時はデフォルト設定を返す

    if not os.path.exists(appconfig.SETTINGS_FILEPATH):
        log_message('warning', f"設定ファイル '{appconfig.SETTINGS_FILENAME}' が見つかりません。デフォルト設定をロードします。")
        return appconfig.DEFAULT_SETTINGS.copy() # デフォルト設定のコピーを返す
    try:
        with open(appconfig.SETTINGS_FILEPATH, 'r', encoding='utf-8') as f:
            settings = json.load(f)
            log_message('info', f"設定が '{appconfig.SETTINGS_FILENAME}' から読み込まれました。")
            return settings
    except json.JSONDecodeError as e:
        log_message('error', f"設定ファイルの読み込み中にエラーが発生しました（JSON形式が無効です）: {e}", exc_info=True)
        return appconfig.DEFAULT_SETTINGS.copy() # エラー時はデフォルト設定を返す
    except IOError as e:
        log_message('error', f"設定ファイルの読み込み中にエラーが発生しました: {e}", exc_info=True)
        return appconfig.DEFAULT_SETTINGS.copy() # エラー時はデフォルト設定を返す
