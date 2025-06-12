# pythonapplicationbase\modules\tests\test_asynctasks.py

import os
import sys
import threading
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock, call, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_asynctasks.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールと依存モジュールをインポート
from modules import asynctasks, logmessages


@pytest.fixture(autouse=True)
def mock_logger_config():
    """logmessages._get_logmessages_log_handling をモックするフィクスチャ"""
    with patch('modules.logmessages._get_logmessages_log_handling') as mock_get_log_handling_func:
        mock_log_message = MagicMock()
        mock_get_log_handling_func.return_value = mock_log_message
        yield mock_log_message

@pytest.fixture
def mock_tk_root():
    """テスト用のTkinterルートウィンドウをモックするフィクスチャ"""
    mock_root = MagicMock(spec=tk.Tk)
    yield mock_root

@pytest.fixture
def mock_thread_pool_executor():
    """asynctasks._executor をモックするフィクスチャ"""
    with patch('modules.asynctasks._executor', autospec=True) as mock_executor:
        yield mock_executor

# --- テストケース ---

def sample_task_func(param1, param2, **kwargs):
    """テスト用のダミータスク関数"""
    if kwargs:
        return f"Task completed with {param1} and {param2} and {kwargs}"
    return f"Task completed with {param1} and {param2}"

def sample_on_complete_func(result):
    """テスト用のダミー完了コールバック関数"""
    pass

def sample_on_error_func(error):
    """テスト用のダミーエラーコールバック関数"""
    pass

def test_run_async_task_successful_completion(
    mock_tk_root, mock_thread_pool_executor, mock_logger_config
):
    """
    非同期タスクが正常に完了し、on_complete_funcが呼び出されるかテスト。
    """
    mock_tk_root.after = MagicMock()

    asynctasks.run_async_task(
        mock_tk_root,
        sample_task_func,
        sample_on_complete_func,
        None,
        "arg1", "arg2", kwarg1="val1"
    )

    mock_thread_pool_executor.submit.assert_called_once()
    _run_task_func = mock_thread_pool_executor.submit.call_args[0][0]
    _run_task_func()

    mock_tk_root.after.assert_called_once_with(0, sample_on_complete_func, "Task completed with arg1 and arg2 and {'kwarg1': 'val1'}")
    
    mock_logger_config.assert_has_calls([
        call('info', "非同期タスク 'sample_task_func' が開始されました。")
    ])


def test_run_async_task_with_error(
    mock_tk_root, mock_thread_pool_executor, mock_logger_config
):
    """
    非同期タスク中にエラーが発生し、on_error_funcが呼び出されるかテスト。
    """
    mock_tk_root.after = MagicMock()

    def failing_task_func():
        raise ValueError("Simulated error")

    asynctasks.run_async_task(
        mock_tk_root,
        failing_task_func,
        sample_on_complete_func,
        on_error_func=sample_on_error_func
    )

    mock_thread_pool_executor.submit.assert_called_once()
    _run_task_func = mock_thread_pool_executor.submit.call_args[0][0]
    _run_task_func()

    mock_tk_root.after.assert_called_once()
    args, _ = mock_tk_root.after.call_args # kwargs は使用しないので _ で受ける
    assert args[0] == 0
    assert args[1] == sample_on_error_func
    assert isinstance(args[2], ValueError)
    
    # ログメッセージのアサーションをより具体的にチェック
    # まず、期待される呼び出し回数を確認
    assert mock_logger_config.call_count == 2
    
    # 最初の呼び出し ('info'ログ) を確認
    info_call_args = mock_logger_config.call_args_list[0]
    assert info_call_args[0][0] == 'info'
    assert info_call_args[0][1] == f"非同期タスク '{failing_task_func.__name__}' が開始されました。"
    
    # 2番目の呼び出し ('error'ログ) を確認
    error_call_args = mock_logger_config.call_args_list[1]
    assert error_call_args[0][0] == 'error'
    assert "非同期タスク 'failing_task_func' の実行中にエラーが発生しました: Simulated error" in error_call_args[0][1]
    assert error_call_args[1].get('exc_info') is True


def test_run_async_task_no_error_callback(
    mock_tk_root, mock_thread_pool_executor, mock_logger_config
):
    """
    on_error_funcがNoneの場合でも、エラー時にログが記録され、デフォルトエラー処理が呼び出されるかテスト。
    """
    mock_tk_root.after = MagicMock()
    with patch('modules.notifications.show_error') as mock_show_error:

        def failing_task_func():
            raise RuntimeError("Another error")

        asynctasks.run_async_task(
            mock_tk_root,
            failing_task_func,
            sample_on_complete_func,
            on_error_func=None
        )

        mock_thread_pool_executor.submit.assert_called_once()
        _run_task_func = mock_thread_pool_executor.submit.call_args[0][0]
        _run_task_func()

        mock_tk_root.after.assert_called_once()
        if mock_tk_root.after.call_args:
            after_callback_func = mock_tk_root.after.call_args[0][1]
            after_callback_func()
        
        # notifications.show_error のアサーションをより具体的にチェック
        mock_show_error.assert_called_once()
        show_error_args, show_error_kwargs = mock_show_error.call_args
        assert show_error_args[0] == "非同期処理エラー"
        assert "処理中にエラーが発生しました:\nAnother error" in show_error_args[1]
        assert show_error_kwargs.get('parent') == mock_tk_root

        # ログメッセージのアサーションをより具体的にチェック
        assert mock_logger_config.call_count == 2
        
        info_call_args = mock_logger_config.call_args_list[0]
        assert info_call_args[0][0] == 'info'
        assert info_call_args[0][1] == f"非同期タスク '{failing_task_func.__name__}' が開始されました。"
        
        error_call_args = mock_logger_config.call_args_list[1]
        assert error_call_args[0][0] == 'error'
        assert "非同期タスク 'failing_task_func' の実行中にエラーが発生しました: Another error" in error_call_args[0][1]
        assert error_call_args[1].get('exc_info') is True


def test_shutdown_thread_pool_executor(mock_thread_pool_executor, mock_logger_config):
    """
    shutdown_executorがThreadPoolExecutorをシャットダウンするかテスト。
    """
    asynctasks.shutdown_executor()
    mock_thread_pool_executor.shutdown.assert_called_once_with(wait=True)
    mock_logger_config.assert_called_once_with('info', "ThreadPoolExecutorがシャットダウンされました。")
