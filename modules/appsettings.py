# file-folder-cryptiontool\modules\appsettings.py

# モジュール識別子: appsettings.py # コピーペースト作業での識別用。除去しないこと

"""
Tkinterアプリケーションのユーザー設定やアプリケーション固有の設定を管理するモジュールスクリプト。
特にAPIキーなどの設定の入力・保存・読み込みをGUIを介して行う機能を提供する。
Tkinterアプリケーション特化 / モジュールタイプ：管理モジュール

利用したいPythonスクリプトへインポートして利用可能:
"from modules import appsettings"

メソッド構成:
├── "APIキーが存在しない場合にTkinterダイアログで入力を促し、安全に保存する"
│   └── "def check_and_prompt_api_key(master_root, current_api_key=None):"
├── "APIキーを入力するためのTkinterダイアログを表示し、保存する"
│   └── "def _prompt_for_api_key(master_root):"
コピペ編集用罫線 '━┃┏┓┛┗┣┳┫┻╋' '─│┌┐┘└├┬┤┴┼'
"""

from __future__ import annotations  # Union "|"

import sys
import tkinter as tk
from tkinter import messagebox, simpledialog

# 管理モジュールのインポート
# appconfigはmain.pyでsys.pathが設定されていることを前提
import appconfig
from modules import (logmessages, notifications, secure_settingsmanager,
                     securedata)


def _prompt_for_api_key(master_root: tk.Tk | tk.Toplevel) -> str | None:
    """
    APIキーを入力するためのTkinterダイアログを表示し、ユーザー入力を返す。
    パスワードのように表示をマスクする。
    この関数はユーザーからの入力のみを責務とし、
    入力されたAPIキーの暗号化や保存は行わない。

    Args:
        master_root (tk.Tk | tk.Toplevel): 親ウィンドウ。

    Returns:
        str | None: 入力されたAPIキー。キャンセルされた場合はNone。
    """
    log_message = logmessages._get_logmessages_log_handling()
    api_key_dialog = notifications.ask_string(
        "APIキー入力",
        "APIキーを入力してください:",
        show='*', # 入力をマスク
        parent=master_root
        )
    if api_key_dialog is None:
        log_message('warning', "APIキーの入力がキャンセルされました。")
    return api_key_dialog # ここで直接結果を返すように修正

def check_and_prompt_api_key(master_root: tk.Tk | tk.Toplevel, current_api_key: str | None = None) -> str | None:
    """
    APIキーが存在しない場合にTkinterダイアログで入力を促し、安全に保存する。
    既にAPIキーが存在する場合は、そのキーを返す。

    Args:
        master_root (tk.Tk | tk.Toplevel): 親ウィンドウ。
        current_api_key (str | None): 現在メモリ上にあるAPIキー（復号化済み）。

    Returns:
        str | None: 利用可能なAPIキー（復号化済み）。取得できない場合はNone。
    """
    log_message = logmessages._get_logmessages_log_handling()

    # 既存のセキュアな設定をロード
    secure_settings = secure_settingsmanager.load_secure_settings()
    encrypted_key_from_file = secure_settings.get("api_key")

    decrypted_key = None

    if current_api_key:
        # メモリ上にAPIキーがある場合、それを使用
        decrypted_key = current_api_key
        log_message('info', "メモリ上のAPIキーを使用します。")
    elif encrypted_key_from_file:
        # ファイルに暗号化されたAPIキーがある場合、復号化を試みる
        log_message('info', "暗号化されたAPIキーをファイルから読み込み、復号化を試みます。")
        decrypted_key = securedata.decrypt_api_key(encrypted_key_from_file)
        if decrypted_key:
            log_message('info', "APIキーがファイルから正常に復号化されました。")
        else:
            notifications.show_error("APIキー復号化エラー", "APIキーの復号化に失敗しました。キーが破損しているか、暗号化キーが変更された可能性があります。", parent=master_root)
            log_message('error', "APIキーの復号化失敗。ユーザーにエラーを通知しました。")

    if decrypted_key:
        return decrypted_key
    else:
        # APIキーが存在しない、または復号化に失敗した場合、ユーザーに入力を促す
        api_key_from_prompt = _prompt_for_api_key(master_root) # 変数名を変更
        if api_key_from_prompt: # ユーザーがキーを入力した場合
            encrypted_key = securedata.encrypt_api_key(api_key_from_prompt)
            if encrypted_key:
                secure_settingsmanager.save_secure_settings({"api_key": encrypted_key})
                notifications.show_info("APIキー保存", "APIキーが安全に保存されました。", parent=master_root)
                log_message('info', "新しいAPIキーが入力され、保存されました。")
                return api_key_from_prompt # ここでapi_key_from_promptを返す
            else:
                notifications.show_error("APIキー保存エラー", "APIキーの暗号化に失敗しました。保存できませんでした。", parent=master_root)
                log_message('error', "APIキーの暗号化失敗により保存できませんでした。")
                return None
        else: # ユーザーがキャンセルした場合
            notifications.show_warning("APIキーなし", "APIキーが入力されていません。機能が制限される可能性があります。", parent=master_root)
            # log_message('warning', "APIキーの入力がキャンセルされました。") # _prompt_for_api_key で既にログ出力されるため重複を避ける
            return None

# コピペ用メソッドコードの例 (使用例として)
"""
# モジュールのインポート設定 (main.pyなどのエントリポイントでsys.pathを設定後)
from modules import appsettings
# from module.ssecuredata import decrypt_api_key, encrypt_api_key # securedataはappsettings内で利用

class YourApplication:
    def __init__(self, master):
        self.master = master
        self.api_key = None
        self._initialize_api_key()

    def _initialize_api_key(self):
        # アプリケーション起動時にAPIキーをチェックし、必要なら入力を促す
        self.api_key = appsettings.check_and_prompt_api_key(self.master, self.api_key)
        if self.api_key:
            print(f"APIキーが設定されました: {self.api_key[:5]}...") # 実際のキーは表示しない
        else:
            print("APIキーが設定されていません。")

# Tkinterアプリケーションのメインループ内で上記クラスを使用
# if __name__ == "__main__":
#     root = tk.Tk()
#     app = YourApplication(root)
#     root.mainloop()
"""
