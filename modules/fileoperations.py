# file-folder-cryptiontool\\modules\\fileoperations.py

# モジュール識別子: fileoperations.py # コピーペースト作業での識別用。除去しないこと

"""
ファイルやディレクトリの基本的な操作を提供するモジュールスクリプト。
汎用性：最高 / モジュールタイプ：単体モジュール

利用したいPythonスクリプトへインポートして利用可能:
"from modules import fileoperations"
"""

from __future__ import annotations

import os
import sys
import tempfile

from modules import logmessages

log_message = logmessages._get_logmessages_log_handling()


def read_text_file(path):
    """UTF-8テキストファイルを読み込む。I/O・デコード例外はそのまま伝播する。"""
    with open(path, "r", encoding="utf-8") as file:
        return file.read()


def write_text_file(path, content):
    """UTF-8テキストファイルを書き込む。親ディレクトリは自動作成しない。"""
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write(content)


def write_text_file_atomic(path, content):
    """同一ディレクトリ内の一時ファイルを使い、UTF-8テキストを置換保存する。"""
    directory = os.path.dirname(os.path.abspath(path))
    basename = os.path.basename(path)
    temp_path = None
    try:
        descriptor, temp_path = tempfile.mkstemp(
            prefix="." + basename + ".", suffix=".tmp", dir=directory
        )
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp_path, path)
        temp_path = None
    finally:
        if temp_path is not None:
            try:
                os.remove(temp_path)
            except OSError:
                pass


def open_file_in_default_app(filepath: str) -> bool:
    """指定されたファイルをOSのデフォルトアプリケーションで開く。"""
    if os.path.exists(filepath):
        try:
            if sys.platform == "win32":
                os.startfile(filepath)
            elif sys.platform == "darwin":
                os.system("open {}".format(filepath))
            else:
                os.system("xdg-open {}".format(filepath))
            log_message('info', "ファイル '{}' をデフォルトアプリケーションで開きました。".format(filepath))
            return True
        except Exception as e:
            log_message('error', "ファイル '{}' を開けませんでした: {}".format(filepath, e), exc_info=True)
            return False
    log_message('warning', "ファイル '{}' が見つかりません。".format(filepath))
    return False


def get_files_in_directory(directory: str) -> list:
    """ディレクトリ直下にあるファイルのパス一覧を返す。"""
    files_list = []
    if not os.path.isdir(directory):
        log_message('error', "ディレクトリ '{}' が見つかりません。".format(directory))
        return []
    try:
        for item in os.listdir(directory):
            item_path = os.path.join(directory, item)
            if os.path.isfile(item_path):
                files_list.append(item_path)
        log_message('debug', "ディレクトリ '{}' から {} 個のファイルを取得しました。".format(directory, len(files_list)))
    except PermissionError as e:
        log_message('error', "ディレクトリ '{}' のファイルをリストできませんでした: {}".format(directory, e), exc_info=True)
    except Exception as e:
        log_message('error', "ディレクトリ '{}' のファイル取得中に予期せぬエラーが発生しました: {}".format(directory, e), exc_info=True)
    return files_list
