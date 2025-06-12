# file-folder-cryptiontool\modules\fileoperations.py

# モジュール識別子: fileoperations.py # コピーペースト作業での識別用。除去しないこと

"""
ファイルやディレクトリの基本的な操作を提供するモジュールスクリプト。
汎用性：最高 / モジュールタイプ：単体モジュール

利用したいPythonスクリプトへインポートして利用可能:
"from modules import fileoperations"

メソッド構成:
├── "指定されたファイルをOSの既定のアプリケーションで開くメソッド"
│   └── "def open_file_in_default_app(filepath):"
├── "ディレクトリ内のすべてのファイルパスを取得する"
│   └── "def get_files_in_directory(directory):"
コピペ編集用罫線 '━┃┏┓┛┗┣┳┫┻╋' '─│┌┐┘└├┬┤┴┼'
"""

from __future__ import annotations

import os
import sys

from modules import logmessages

log_message = logmessages._get_logmessages_log_handling()

def open_file_in_default_app(filepath: str) -> bool:
    """
    指定されたファイルをOSのデフォルトアプリケーションで開く。

    Args:
        filepath (str): 開くファイルの絶対パスまたは相対パス。

    Returns:
        bool: ファイルを開く処理が成功した場合はTrue、失敗した場合はFalse。
    """
    if os.path.exists(filepath):
        try:
            if sys.platform == "win32":
                os.startfile(filepath) # Windowsの場合
            elif sys.platform == "darwin":
                os.system(f"open {filepath}") # macOSの場合
            else:
                os.system(f"xdg-open {filepath}") # Linuxの場合
            log_message('info', f"ファイル '{filepath}' をデフォルトアプリケーションで開きました。")
            return True
        except Exception as e:
            log_message('error', f"ファイル '{filepath}' を開けませんでした: {e}", exc_info=True)
            return False
    else:
        log_message('warning', f"ファイル '{filepath}' が見つかりません。")
        return False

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
