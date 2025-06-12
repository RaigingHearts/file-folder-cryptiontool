# file-folder-cryptiontool\modules\asynctasks.py

# モジュール識別子: asynctasks.py # コピーペースト作業での識別用。除去しないこと

"""
Tkinterアプリケーション用の非同期タスク管理モジュールスクリプト。
時間のかかる処理をGUIスレッドとは別のスレッドで実行し、GUIのフリーズを防ぐ。
処理の進捗状況をGUIにフィードバックするメカニズムを提供する。
汎用性：中 (Tkinterアプリケーション特化) / モジュールタイプ：管理モジュール

利用したいPythonスクリプトへインポートして利用可能:
"from modules import asynctasks"

メソッド構成:
├── "非同期タスクを実行し、完了時にコールバックを呼び出す"
│   └── "def run_async_task(master_root, task_func, on_complete_func, on_error_func=None, *args, **kwargs):"
コピペ編集用罫線 '━┃┏┓┛┗┣┳┫┻╋' '─│┌┐┘└├┬┤┴┼'
"""

from __future__ import annotations

import os
import sys
import threading
import tkinter as tk
from collections.abc import Callable  # Callable をインポート
from concurrent.futures import ThreadPoolExecutor

from modules import logmessages

# スレッドプールをグローバルに保持（アプリケーションのライフサイクルで管理）
_executor = ThreadPoolExecutor(max_workers=os.cpu_count() or 1)

def run_async_task(
    master_root: tk.Tk | tk.Toplevel,
    task_func: Callable, # callable から Callable に変更
    on_complete_func: Callable, # callable から Callable に変更
    on_error_func: Callable | None = None, # callable から Callable に変更
    *args,
    **kwargs
):
    """
    時間のかかる処理を非同期で実行し、完了時またはエラー時にGUIスレッドでコールバックを呼び出す。

    Args:
        master_root (tk.Tk | tk.Toplevel): GUIのメインウィンドウ。
        task_func (Callable): 別スレッドで実行する関数。
                                戻り値はon_complete_funcに渡される。
        on_complete_func (Callable): task_funcが正常に完了したときにGUIスレッドで呼び出す関数。
                                    task_funcの戻り値を受け取る。
        on_error_func (Callable | None): task_funcで例外が発生したときにGUIスレッドで呼び出す関数。
                                        発生した例外オブジェクトを受け取る。Noneの場合、デフォルトのエラー処理を行う。
        *args: task_funcに渡す位置引数。
        **kwargs: task_funcに渡すキーワード引数。
    """
    log_message = logmessages._get_logmessages_log_handling()

    def _run_task():
        """タスクを実行し、結果をGUIスレッドにポストする内部関数"""
        try:
            result = task_func(*args, **kwargs)
            # GUIスレッドでon_complete_funcを呼び出す
            master_root.after(0, on_complete_func, result)
        except Exception as e:
            log_message('error', f"非同期タスク '{task_func.__name__}' の実行中にエラーが発生しました: {e}", exc_info=True)
            # GUIスレッドでon_error_funcを呼び出す
            if on_error_func:
                master_root.after(0, on_error_func, e)
            else:
                # デフォルトのエラー処理 (notificationsモジュールを使用)
                # notificationsモジュールも動的にインポートする
                try:
                    from modules import notifications

                    # afterメソッドの引数を修正: lambdaの引数として 'e' を渡すように変更
                    master_root.after(0, lambda error_obj=e: notifications.show_error("非同期処理エラー", f"処理中にエラーが発生しました:\n{error_obj}", parent=master_root))
                except ImportError:
                    master_root.after(0, lambda error_obj=e: print(f"Error in async task: {error_obj}"))

    # スレッドプールにタスクを投入
    _executor.submit(_run_task)
    log_message('info', f"非同期タスク '{task_func.__name__}' が開始されました。")

# アプリケーション終了時にスレッドプールをシャットダウンするためのフック
def shutdown_executor():
    log_message = logmessages._get_logmessages_log_handling()
    """アプリケーション終了時にThreadPoolExecutorをシャットダウンする"""
    _executor.shutdown(wait=True)
    log_message('info', "ThreadPoolExecutorがシャットダウンされました。")

# アプリケーションのメインループ終了時にshutdown_executorが呼ばれるようにする
# main.pyのApplicationクラスの__init__や_on_closingで呼び出すことを推奨
# 例: atexit.register(shutdown_executor)

# コピペ用メソッドコードの例 (使用例として)
"""
# モジュールのインポート設定
import asynctasks
import loggerconfig
import tkinter as tk
from tkinter import ttk, messagebox

class YourApplication:
    def __init__(self, master):
        self.master = master
        # 進捗表示用のウィジェットを準備
        self.progress_label = ttk.Label(master, text="準備完了")
        self.progress_label.pack()
        self.progress_bar = ttk.Progressbar(master, orient="horizontal", length=200, mode="determinate")
        self.progress_bar.pack()
        
        ttk.Button(master, text="タスク開始", command=self._start_my_task).pack()

    def _start_my_task(self):
        # GUIを初期状態に戻す
        tk_asynctasks.update_progress_gui(self.master, self.progress_label, self.progress_bar, 0, 0, "タスク開始中...")
        
        # 時間のかかるタスクを別スレッドで実行
        tk_asynctasks.run_task_in_thread(
            self.master, 
            self._my_long_running_task, 
            "arg1", "arg2", 
            progress_callback=self._on_task_progress,
            confirm_callback=self._on_task_confirm
        )

    def _my_long_running_task(self, param1, param2, progress_callback, confirm_callback):
        # ここに時間のかかる処理を記述
        loggerconfig.log_message('info', f"長時間タスク開始: {param1}, {param2}")
        total_items = 100
        for i in range(total_items):
            # 処理の進捗をGUIに通知
            progress_callback(i + 1, total_items, f"処理中... ({i+1}/{total_items})")
            
            # 例: APIクォータ制限に近づいた場合にユーザーに確認
            if i == 50:
                if not confirm_callback("50%完了しました。続行しますか？"):
                    loggerconfig.log_message('info', "ユーザーがタスクを中断しました。")
                    break
            
            # 実際の処理（例: 時間のかかる計算やI/O）
            import time
            time.sleep(0.05)
        
        logger_config.log_message('info', "長時間タスク完了。")
        # 最終的なGUI更新（完了メッセージなど）
        tk_asynctasks.update_progress_gui(self.master, self.progress_label, self.progress_bar, total_items, total_items, "タスク完了！")

    def _on_task_progress(self, current, total, message):
        # _my_long_running_taskから呼び出される進捗更新コールバック
        tk_asynctasks.update_progress_gui(self.master, self.progress_label, self.progress_bar, current, total, message)

    def _on_task_confirm(self, message):
        # _my_long_running_taskから呼び出される確認コールバック
        return tk_asynctasks.confirm_continuation_gui(self.master, message)

# アプリケーション実行部分
if __name__ == "__main__":
    root = tk.Tk()
    root.title(f"{AppTitle}")
    app = YourApplication(root)
    root.mainloop()
"""
