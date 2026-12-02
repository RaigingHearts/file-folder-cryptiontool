# file-folder-cryptiontool\\modules\\datahandler.py

# モジュール識別子: datahandler.py # コピーペースト作業での識別用。除去しないこと

"""
JSONデータの整形とJSONファイルへの保存・読込を行うモジュールスクリプト。
汎用性：最高 / モジュールタイプ：単体モジュール

利用したいPythonスクリプトへインポートして利用可能:
"from modules import datahandler"

メソッド構成:
├── "JSONデータをファイルから読み込むメソッド"
│   └── "def read_json_file(path):"
└── "JSONデータを整形してJSONファイルに保存するメソッド"
    └── "def save_json_to_file(data, filename, output_dir=None):"
コピペ編集用罫線 '━┃┏┓┛┗┣┳┫┻╋' '─│┌┐┘└├┬┤┴┼'
"""

from __future__ import annotations

import json
import os
import sys

from modules import logmessages

log_message = logmessages._get_logmessages_log_handling()


def read_json_file(path):
    """
    UTF-8のJSONファイルを読み込み、JSON値そのものを返す。

    Args:
        path (str or os.PathLike): 読み込むJSONファイルのパス。

    Returns:
        object: JSONとしてデコードされた値。null、空リスト、空オブジェクト等も
            正常なJSON値として返す。

    Raises:
        FileNotFoundError: ファイルが存在しない場合。
        json.JSONDecodeError: JSON構文が不正な場合。
        UnicodeDecodeError: UTF-8としてデコードできない場合。
        OSError: その他のファイルI/Oに失敗した場合。

    例外は呼出側で種類に応じて処理できるよう、そのまま伝播させる。
    YouTube等のアプリケーション固有の構造検証は行わない。
    """
    with open(path, 'r', encoding='utf-8') as file:
        return json.load(file)


def save_json_to_file(data: dict, filename: str, output_dir: str | None = None) -> bool:
    """
    JSONデータを整形してJSONファイルに保存する。

    Args:
        data (dict): 保存するJSONデータ。
        filename (str): 保存するファイル名。
        output_dir (str, optional): 出力先のディレクトリパス。Noneの場合、実行スクリプトのディレクトリ。

    Returns:
        bool: ファイルの保存が成功した場合はTrue、失敗した場合はFalse。
    """
    file_path = ""
    try: # ここにTypeErrorを捕捉するためのtryブロックを追加
        if output_dir:
            # 指定された出力ディレクトリが存在しない場合、作成を試みる
            if not os.path.exists(output_dir):
                try:
                    os.makedirs(output_dir)
                    log_message('info', f"出力ディレクトリ '{output_dir}' を作成しました。")
                except OSError as e:
                    log_message('error', f"ディレクトリ '{output_dir}' の作成中にエラーが発生しました: {e}", exc_info=True)
                    return False
            file_path = os.path.join(output_dir, filename)
        else:
            # output_dirが指定されない場合、実行スクリプトのディレクトリを基準とする
            current_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
            file_path = os.path.join(current_dir, filename)

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        log_message('info', f"JSONデータが '{file_path}' に保存されました。") # フルパスでログを出す
        return True
    except IOError as e:
        log_message('error', f"JSONファイルの保存中にエラーが発生しました: {e}", exc_info=True)
        return False
    except TypeError as e: # 追加：JSONシリアライズエラーやパス結合エラーを捕捉
        log_message('error', f"JSONデータの整形またはパス結合中にエラーが発生しました: {e}", exc_info=True)
        return False
    except Exception as e:
        log_message('error', f"JSONファイルの保存中に予期せぬエラーが発生しました: {e}", exc_info=True)
        return False
