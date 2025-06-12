# file-folder-cryptiontool\modules\notifications.py

# モジュール識別子: notifications.py # コピーペースト作業での識別用。除去しないこと

"""
Tkinterアプリケーション内でユーザーにメッセージや通知を一貫した方法で表示するためのモジュールスクリプト。
情報メッセージ、警告、エラー、確認ダイアログなど、様々な種類のメッセージに対応する。
汎用性：中 (Tkinterアプリケーション特化) / モジュールタイプ：ユーティリティモジュール

利用したいPythonスクリプトへインポートして利用可能:
"from modules import notifications"

メソッド構成:
├── "情報メッセージボックスを表示する"
│   └── "def show_info(title, message, parent=None):"
├── "警告メッセージボックスを表示する"
│   └── "def show_warning(title, message, parent=None):"
├── "エラーメッセージボックスを表示する"
│   └── "def show_error(title, message, parent=None):"
├── "はい/いいえの確認ダイアログを表示する"
│   └── "def ask_yes_no(title, message, parent=None):"
├── "文字列入力ダイアログを表示する"
│   └── "def ask_string(title, prompt, initialvalue=None, show='*', parent=None):"
├── "カスタムファイル選択ダイアログを表示し、選択されたファイルパスを返す"
│   └── "def show_file_selection_dialog(master_root, title, options):"
コピペ編集用罫線 '━┃┏┓┛┗┣┳┫┻╋' '─│┌┐┘└├┬┤┴┼'
"""
from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import messagebox, simpledialog

from modules import logmessages


def show_info(title: str, message: str, parent: tk.Tk | tk.Toplevel | None = None):
    """
    情報メッセージボックスを表示する。

    Args:
        title (str): メッセージボックスのタイトル。
        message (str): 表示するメッセージ。
        parent (tk.Tk | tk.Toplevel | None): 親ウィンドウ。
    """
    log_message = logmessages._get_logmessages_log_handling()
    messagebox.showinfo(title, message, parent=parent)
    log_message('info', f"GUI情報メッセージ: {title} - {message}")

def show_warning(title: str, message: str, parent: tk.Tk | tk.Toplevel | None = None):
    """
    警告メッセージボックスを表示する。

    Args:
        title (str): メッセージボックスのタイトル。
        message (str): 表示するメッセージ。
        parent (tk.Tk | tk.Toplevel | None): 親ウィンドウ。
    """
    log_message = logmessages._get_logmessages_log_handling()
    messagebox.showwarning(title, message, parent=parent)
    log_message('warning', f"GUI警告メッセージ: {title} - {message}")

def show_error(title: str, message: str, parent: tk.Tk | tk.Toplevel | None = None):
    """
    エラーメッセージボックスを表示する。

    Args:
        title (str): メッセージボックスのタイトル。
        message (str): 表示するメッセージ。
        parent (tk.Tk | tk.Toplevel | None): 親ウィンドウ。
    """
    log_message = logmessages._get_logmessages_log_handling()
    messagebox.showerror(title, message, parent=parent)
    log_message('error', f"GUIエラーメッセージ: {title} - {message}")

def ask_yes_no(title: str, message: str, parent: tk.Tk | tk.Toplevel | None = None) -> bool:
    """
    はい/いいえの確認ダイアログを表示する。

    Args:
        title (str): ダイアログのタイトル。
        message (str): 表示する質問メッセージ。
        parent (tk.Tk | tk.Toplevel | None): 親ウィンドウ。

    Returns:
        bool: ユーザーが「はい」を選択した場合はTrue、それ以外はFalse。
    """
    log_message = logmessages._get_logmessages_log_handling()
    result = messagebox.askyesno(title, message, parent=parent)
    log_message('info', f"GUI Yes/No確認ダイアログ: {title} - {message} -> Result: {result}")
    return result

def ask_string(title: str, prompt: str, initialvalue: str | None = None, show: str = '*', parent: tk.Tk | tk.Toplevel | None = None) -> str | None:
    """
    文字列入力ダイアログを表示する。

    Args:
        title (str): ダイアログのタイトル。
        prompt (str): 入力を促すメッセージ。
        initialvalue (str | None): 入力フィールドの初期値。
        show (str): 入力文字の表示形式 ('*'でマスク、''でそのまま表示)。
        parent (tk.Tk | tk.Toplevel | None): 親ウィンドウ。

    Returns:
        str | None: 入力された文字列。キャンセルされた場合はNone。
    """
    log_message = logmessages._get_logmessages_log_handling()
    user_input = simpledialog.askstring(title, prompt, initialvalue=initialvalue, show=show, parent=parent)
    log_message('info', f"GUI文字列入力ダイアログ: {title} - Prompt: {prompt} -> Input: {'*' * len(user_input) if user_input and show == '*' else user_input}")
    return user_input

def show_file_selection_dialog(master_root: tk.Tk, title: str, options: list[tuple[str, str]]) -> str | None:
    """
    カスタムファイル選択ダイアログを表示し、選択されたファイルパスを返す。
    このダイアログは、特定のファイルパスのリストからユーザーに選択させる場合に利用する。

    Args:
        master_root (tk.Tk): メインのTkinterルートウィンドウ。
        title (str): ダイアログのタイトル。
        options (list[tuple[str, str]]): (表示名, ファイルパス) のタプルのリスト。

    Returns:
        str | None: 選択されたファイルパス。キャンセルされた場合はNone。
    """
    log_message = logmessages._get_logmessages_log_handling()

    dialog = tk.Toplevel(master_root)
    dialog.title(title)
    dialog.transient(master_root) # 親ウィンドウの上に表示
    dialog.grab_set() # モーダルにする

    selected_path = tk.StringVar()

    tk.Label(dialog, text="ファイルを選択してください:").pack(padx=10, pady=5)

    listbox_frame = tk.Frame(dialog)
    listbox_frame.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

    listbox = tk.Listbox(listbox_frame, selectmode=tk.SINGLE, height=len(options) if len(options) < 10 else 10)
    listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    scrollbar = tk.Scrollbar(listbox_frame, orient=tk.VERTICAL, command=listbox.yview)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    listbox.config(yscrollcommand=scrollbar.set)

    for display_name, file_path in options:
        listbox.insert(tk.END, f"{display_name} ({file_path})")

    def on_select():
        selection_indices = listbox.curselection()
        if selection_indices:
            index = selection_indices[0]
            selected_path.set(options[index][1])
            dialog.destroy()
        else:
            messagebox.showwarning("選択なし", "ファイルを選択してください。", parent=dialog)
            selected_path.set("") # ← この行を追加またはコメントアウトを解除
            # log_message('warning', "ファイル選択ダイアログ: ファイルが選択されませんでした。") # ← この行を追加またはコメントアウトを解除
            # 上記のwarningログはshow_warning内部で出力されるため、ここでは不要

    def on_cancel():
        selected_path.set("") # キャンセル時は空文字列を設定
        dialog.destroy()
        # テストのログメッセージと合わせるために、infoレベルで記録
        # ↓↓↓ この行を削除またはコメントアウトしてください ↓↓↓
        # log_message('info', f"File selection dialog: {title} -> Result: Cancelled") # ← この行を追加またはコメントアウトを解除

    button_frame = tk.Frame(dialog)
    button_frame.pack(pady=5)

    tk.Button(button_frame, text="選択", command=on_select).pack(side=tk.LEFT, padx=5)
    tk.Button(button_frame, text="キャンセル", command=on_cancel).pack(side=tk.LEFT, padx=5)

    master_root.wait_window(dialog) # ダイアログが閉じるまで待機

    result = selected_path.get()
    # 選択なしで「選択」ボタンを押した場合もselected_pathは""になるため、"Cancelled"とログに表示
    log_message('info', f"File selection dialog: {title} -> Result: {result if result else 'Cancelled'}") 
    return result if result else None # 空文字列の場合はNoneを返す

# コピペ用メソッドコードの例 (使用例として)
"""
import tkinter as tk
from tkinter import ttk

# モジュールのインポート設定
import notifications


class YourApplication:
    def __init__(self, master):
        self.master = master
        master.title("通知テストアプリ")
        
        ttk.Button(master, text="情報表示", command=self._show_info_example).pack(pady=5)
        ttk.Button(master, text="警告表示", command=self._show_warning_example).pack(pady=5)
        ttk.Button(master, text="エラー表示", command=self._show_error_example).pack(pady=5)
        ttk.Button(master, text="確認ダイアログ", command=self._ask_yes_no_example).pack(pady=5)
        ttk.Button(master, text="文字列入力", command=self._ask_string_example).pack(pady=5)
        ttk.Button(master, text="ファイル選択ダイアログ", command=self._show_file_selection_example).pack(pady=5)

    def _show_info_example(self):
        tk_notifications.show_info("情報", "これは情報メッセージです。", parent=self.master)

    def _show_warning_example(self):
        tk_notifications.show_warning("警告", "これは警告メッセージです。", parent=self.master)

    def _show_error_example(self):
        tk_notifications.show_error("エラー", "これはエラーメッセージです。", parent=self.master)

    def _ask_yes_no_example(self):
        if tk_notifications.ask_yes_no("確認", "続行しますか？", parent=self.master):
            print("ユーザーは「はい」を選択しました。")
        else:
            print("ユーザーは「いいえ」を選択しました。")

    def _ask_string_example(self):
        user_input = tk_notifications.ask_string("入力", "何か入力してください:", initialvalue="デフォルト値", parent=self.master)
        if user_input is not None:
            print(f"入力された文字列: {user_input}")
        else:
            print("入力がキャンセルされました。")

    def _show_file_selection_example(self):
        import os

        # 仮のファイルパスリスト
        options = [
            ("ファイルA", os.path.join(os.getcwd(), "test_file_a.txt")),
            ("ファイルB (ログ)", os.path.join(os.getcwd(), "logs", "app.log")),
            ("ファイルC (設定)", os.path.join(os.getcwd(), "config", "settings.json")),
        ]
        
        # 存在しないファイルはオプションから除外するなどのロジックを呼び出し元で実装することが推奨
        # 例: options = [(label, path) for label, path in options if os.path.exists(path)]

        selected_file = tk_notifications.show_file_selection_dialog(self.master, "ファイルを選択", options)
        if selected_file:
            print(f"選択されたファイル: {selected_file}")
        else:
            print("ファイル選択がキャンセルされました。")

if __name__ == "__main__":
    root = tk.Tk()
    app = YourApplication(root)
    root.mainloop()
"""
