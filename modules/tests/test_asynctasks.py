# file-folder-cryptiontool\modules\tests\test_asynctasks.py

import os
import sys
import time
import tkinter as tk
from unittest.mock import MagicMock, call, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_asynctasks.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールをインポート
from modules import asynctasks


# loggerconfigのモック
@pytest.fixture(autouse=True)
def mock_logger_config():
    with patch('modules.asynctasks._get_logger_config_log_message') as mock_get_log_message:
        mock_log_message = MagicMock()
        mock_get_log_message.return_value = mock_log_message
        yield mock_log_message

@pytest.fixture
def mock_tk_root():
    """テスト用のTkinterルートウィンドウを作成し、テスト後に破棄するフィクスチャ"""
    root = tk.Tk()
    root.withdraw() # ウィンドウを非表示にする
    yield root
    root.destroy()

@pytest.fixture(autouse=True)
def cleanup_executor():
    """テスト後にThreadPoolExecutorをシャットダウンするフィクスチャ"""
    yield
    # テスト後にThreadPoolExecutorをシャットダウン
    asynctasks.shutdown_executor()

def test_run_async_task_success(mock_tk_root, mock_logger_config):
    """非同期タスクが成功し、on_complete_funcが呼び出されるかテスト"""
    mock_task_func = MagicMock(return_value="Task Result")
    mock_on_complete_func = MagicMock()
    mock_on_error_func = MagicMock()

    asynctasks.run_async_task(
        mock_tk_root,
        mock_task_func,
        mock_on_complete_func,
        mock_on_error_func,
        "arg1", kwarg="value"
    )

    # タスクが別スレッドで実行されるため、少し待つ必要がある
    # Tkinterのafterが呼ばれるのを待つために、Tkinterのイベントループを短時間処理する
    mock_tk_root.update_idletasks()
    mock_tk_root.after(100, mock_tk_root.quit) # 短時間で終了させる
    mock_tk_root.mainloop() # イベントループを回す

    mock_task_func.assert_called_once_with("arg1", kwarg="value")
    mock_on_complete_func.assert_called_once_with("Task Result")
    mock_on_error_func.assert_not_called()
    mock_logger_config.assert_called_with('info', f"非同期タスク '{mock_task_func.__name__}' が開始されました。")

def test_run_async_task_error(mock_tk_root, mock_logger_config):
    """非同期タスクがエラーを発生させ、on_error_funcが呼び出されるかテスト"""
    mock_task_func = MagicMock(side_effect=ValueError("Test Error"))
    mock_on_complete_func = MagicMock()
    mock_on_error_func = MagicMock()

    asynctasks.run_async_task(
        mock_tk_root,
        mock_task_func,
        mock_on_complete_func,
        mock_on_error_func
    )

    mock_tk_root.update_idletasks()
    mock_tk_root.after(100, mock_tk_root.quit)
    mock_tk_root.mainloop()

    mock_task_func.assert_called_once()
    mock_on_complete_func.assert_not_called()
    mock_on_error_func.assert_called_once()
    assert isinstance(mock_on_error_func.call_args[0][0], ValueError)
    mock_logger_config.assert_any_call('error', f"非同期タスク '{mock_task_func.__name__}' の実行中にエラーが発生しました: Test Error", exc_info=True)

@patch('modules.notifications.showerror')
def test_run_async_task_error_default_handler(mock_showerror, mock_tk_root, mock_logger_config):
    """on_error_funcがNoneの場合、デフォルトのエラーハンドラー（notifications.showerror）が呼び出されるかテスト"""
    mock_task_func = MagicMock(side_effect=RuntimeError("Another Error"))
    mock_on_complete_func = MagicMock()

    asynctasks.run_async_task(
        mock_tk_root,
        mock_task_func,
        mock_on_complete_func,
        on_error_func=None # デフォルトハンドラーを使用
    )

    mock_tk_root.update_idletasks()
    mock_tk_root.after(100, mock_tk_root.quit)
    mock_tk_root.mainloop()

    mock_task_func.assert_called_once()
    mock_on_complete_func.assert_not_called()
    mock_showerror.assert_called_once()
    assert "Another Error" in mock_showerror.call_args[0][1] # エラーメッセージが含まれることを確認
    mock_logger_config.assert_any_call('error', f"非同期タスク '{mock_task_func.__name__}' の実行中にエラーが発生しました: Another Error", exc_info=True)

def test_shutdown_executor(mock_logger_config):
    """shutdown_executorがThreadPoolExecutorをシャットダウンするかテスト"""
    # run_async_taskを一度呼び出してexecutorをアクティブにする
    mock_tk_root = MagicMock()
    mock_task_func = MagicMock()
    mock_on_complete_func = MagicMock()
    asynctasks.run_async_task(mock_tk_root, mock_task_func, mock_on_complete_func)
    
    with patch.object(asynctasks._executor, 'shutdown') as mock_shutdown:
        asynctasks.shutdown_executor()
        mock_shutdown.assert_called_once_with(wait=True)
        mock_logger_config.assert_called_with('info', "ThreadPoolExecutorがシャットダウンされました。")

