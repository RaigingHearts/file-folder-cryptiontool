# file-folder-cryptiontool\modules\tests\test_loggerconfig.py

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from unittest.mock import MagicMock, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_loggerconfig.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールと依存モジュールをインポート
import appconfig
from modules import loggerconfig

# テスト用のAppdataディレクトリとログファイルパスを設定
TEST_APPDATA_DIR = os.path.join(project_root_for_import, "test_appdata_logger")
TEST_LOG_FILE_PATH = os.path.join(TEST_APPDATA_DIR, "test_app.log")

@pytest.fixture(autouse=True)
def setup_teardown_logger():
    """テストごとにロガー設定をリセットし、テスト用ディレクトリを作成/削除するフィクスチャ"""
    # appconfigのパスをテスト用に一時的に変更
    original_appdata_dir = appconfig.APPDATA_DIR
    original_log_file_path = appconfig.LOG_FILE_PATH
    appconfig.APPDATA_DIR = TEST_APPDATA_DIR
    appconfig.LOG_FILE_PATH = TEST_LOG_FILE_PATH

    # ロガーハンドラーをクリアして再設定
    for handler in list(loggerconfig._logger.handlers):
        loggerconfig._logger.removeHandler(handler)
        handler.close()

    # テスト用ディレクトリが存在しない場合は作成
    if not os.path.exists(TEST_APPDATA_DIR):
        os.makedirs(TEST_APPDATA_DIR)

    # ロガーにファイルハンドラーとコンソールハンドラーを再追加
    test_file_handler = RotatingFileHandler(
        appconfig.LOG_FILE_PATH,
        maxBytes=1048576,
        backupCount=5,
        encoding='utf-8'
    )
    test_file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
    loggerconfig._logger.addHandler(test_file_handler)

    test_console_handler = logging.StreamHandler(sys.stdout)
    test_console_handler.setFormatter(logging.Formatter('%(levelname)s - %(message)s'))
    loggerconfig._logger.addHandler(test_console_handler)

    yield # テスト実行

    # テスト後のクリーンアップ
    test_file_handler.close()
    loggerconfig._logger.removeHandler(test_file_handler)
    loggerconfig._logger.removeHandler(test_console_handler)

    if os.path.exists(TEST_APPDATA_DIR):
        import shutil
        shutil.rmtree(TEST_APPDATA_DIR)

    # appconfigのパスを元に戻す
    appconfig.APPDATA_DIR = original_appdata_dir
    appconfig.LOG_FILE_PATH = original_log_file_path

def test_log_message_info():
    """log_message関数がINFOレベルのメッセージを正しく記録するかテスト"""
    message = "This is an info message."
    loggerconfig.log_message('info', message)
    
    with open(TEST_LOG_FILE_PATH, 'r', encoding='utf-8') as f:
        log_content = f.read()
    assert message in log_content
    assert "INFO" in log_content

def test_log_message_error_with_exc_info():
    """log_message関数がERRORレベルのメッセージと例外情報を正しく記録するかテスト"""
    message = "An error occurred."
    try:
        raise ValueError("Test Error")
    except ValueError:
        loggerconfig.log_message('error', message, exc_info=True)
    
    with open(TEST_LOG_FILE_PATH, 'r', encoding='utf-8') as f:
        log_content = f.read()
    assert message in log_content
    assert "ERROR" in log_content
    assert "ValueError: Test Error" in log_content # 例外情報が含まれていることを確認

def test_log_message_unknown_level():
    """log_message関数が未知のログレベルをINFOとして記録するかテスト"""
    message = "Unknown level message."
    loggerconfig.log_message('unknown', message)
    
    with open(TEST_LOG_FILE_PATH, 'r', encoding='utf-8') as f:
        log_content = f.read()
    assert message in log_content
    assert "INFO" in log_content
    assert "未知のログレベル 'unknown'" in log_content

@patch('tkinter.Toplevel')
@patch('tkinter.scrolledtext.ScrolledText')
@patch('os.path.exists')
@patch('builtins.open', new_callable=MagicMock)
def test_show_log_window(mock_open, mock_exists, MockScrolledText, MockToplevel):
    """show_log_window関数がログウィンドウを表示し、内容を読み込むかテスト"""
    mock_exists.return_value = True
    mock_file_content = "Log line 1\nLog line 2"
    mock_open.return_value.__enter__.return_value.read.return_value = mock_file_content

    loggerconfig.show_log_window()

    MockToplevel.assert_called_once() # Toplevelウィンドウが作成されたことを確認
    MockScrolledText.assert_called_once() # ScrolledTextが作成されたことを確認
    
    # ScrolledTextのインスタンスを取得し、insertとseeが呼ばれたことを確認
    text_area_instance = MockScrolledText.return_value
    text_area_instance.delete.assert_called_with('1.0', 'end')
    text_area_instance.insert.assert_called_with('end', mock_file_content)
    text_area_instance.see.assert_called_with('end')

    # ログファイルが存在しない場合のテスト
    mock_exists.return_value = False
    mock_open.reset_mock()
    text_area_instance.reset_mock()

    loggerconfig.show_log_window()
    text_area_instance.insert.assert_called_with('end', "ログファイルはまだ存在しません。")

