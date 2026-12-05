# file-folder-cryptiontool\\modules\\datahandler.py

# モジュール識別子: datahandler.py # コピーペースト作業での識別用。除去しないこと

"""
JSONデータの整形とJSONファイルへの保存・読込を行うモジュールスクリプト。
汎用性：最高 / モジュールタイプ：単体モジュール

利用したいPythonスクリプトへインポートして利用可能:
"from modules import datahandler"
"""

from __future__ import annotations

import json
import os
import sys
import tempfile

from modules import logmessages

log_message = logmessages._get_logmessages_log_handling()


def read_json_file(path):
    """UTF-8のJSONファイルを読み込み、デコードされたJSON値を返す。"""
    with open(path, 'r', encoding='utf-8') as file:
        return json.load(file)


def write_json_file(path, data):
    """JSON値をUTF-8で保存する。例外は呼出側へ伝播する。"""
    with open(path, 'w', encoding='utf-8', newline='') as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def write_json_file_atomic(path, data):
    """JSON値を同一ディレクトリ内の一時ファイルへ書き、成功後に置換する。"""
    directory = os.path.dirname(os.path.abspath(path))
    basename = os.path.basename(path)
    temp_path = None
    try:
        descriptor, temp_path = tempfile.mkstemp(
            prefix="." + basename + ".", suffix=".tmp", dir=directory
        )
        with os.fdopen(descriptor, 'w', encoding='utf-8', newline='') as file:
            json.dump(data, file, indent=4, ensure_ascii=False)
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


def save_json_to_file(data: dict, filename: str, output_dir: str = None) -> bool:
    """
    既存互換API。保存成功時True、失敗時Falseを返す既存契約を維持する。
    """
    try:
        if output_dir:
            if not os.path.exists(output_dir):
                try:
                    os.makedirs(output_dir)
                    log_message('info', "出力ディレクトリ '{}' を作成しました。".format(output_dir))
                except OSError as e:
                    log_message('error', "ディレクトリ '{}' の作成中にエラーが発生しました: {}".format(output_dir, e), exc_info=True)
                    return False
            file_path = os.path.join(output_dir, filename)
        else:
            current_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
            file_path = os.path.join(current_dir, filename)

        with open(file_path, 'w', encoding='utf-8') as file:
            json.dump(data, file, indent=4, ensure_ascii=False)
        log_message('info', "JSONデータが '{}' に保存されました。".format(file_path))
        return True
    except IOError as e:
        log_message('error', "JSONファイルの保存中にエラーが発生しました: {}".format(e), exc_info=True)
        return False
    except TypeError as e:
        log_message('error', "JSONデータの整形またはパス結合中にエラーが発生しました: {}".format(e), exc_info=True)
        return False
    except Exception as e:
        log_message('error', "JSONファイルの保存中に予期せぬエラーが発生しました: {}".format(e), exc_info=True)
        return False
