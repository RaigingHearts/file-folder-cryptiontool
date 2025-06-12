# file-folder-cryptiontool\modules\tests\test_fileoperations.py

import os
import sys
from unittest.mock import MagicMock, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_fileoperations.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールをインポート
from modules import fileoperations


# loggerconfigのモック
@pytest.fixture(autouse=True)
def mock_logger_config():
    with patch('modules.fileoperations._get_logger_config_log_message') as mock_get_log_message:
        mock_log_message = MagicMock()
        mock_get_log_message.return_value = mock_log_message
        yield mock_log_message

@pytest.fixture
def dummy_file(tmp_path):
    """一時的なダミーファイルを作成し、パスを返すフィクスチャ"""
    file_path = tmp_path / "dummy.txt"
    file_path.write_text("test content")
    return str(file_path)

def test_open_file_in_default_app_success_windows(dummy_file, mock_logger_config):
    """Windows環境でファイルを開く処理が成功するかテスト"""
    with patch('sys.platform', 'win32'):
        with patch('os.startfile') as mock_startfile:
            result = fileoperations.open_file_in_default_app(dummy_file)
            assert result is True
            mock_startfile.assert_called_once_with(dummy_file)
            mock_logger_config.assert_called_once_with('info', f"ファイル '{dummy_file}' をデフォルトアプリケーションで開きました。")

def test_open_file_in_default_app_success_macos(dummy_file, mock_logger_config):
    """macOS環境でファイルを開く処理が成功するかテスト"""
    with patch('sys.platform', 'darwin'):
        with patch('os.system') as mock_system:
            result = fileoperations.open_file_in_default_app(dummy_file)
            assert result is True
            mock_system.assert_called_once_with(f"open {dummy_file}")
            mock_logger_config.assert_called_once_with('info', f"ファイル '{dummy_file}' をデフォルトアプリケーションで開きました。")

def test_open_file_in_default_app_success_linux(dummy_file, mock_logger_config):
    """Linux環境でファイルを開く処理が成功するかテスト"""
    with patch('sys.platform', 'linux'): # または 'posix'
        with patch('os.system') as mock_system:
            result = fileoperations.open_file_in_default_app(dummy_file)
            assert result is True
            mock_system.assert_called_once_with(f"xdg-open {dummy_file}")
            mock_logger_config.assert_called_once_with('info', f"ファイル '{dummy_file}' をデフォルトアプリケーションで開きました。")

def test_open_file_in_default_app_file_not_found(mock_logger_config):
    """ファイルが見つからない場合にFalseを返すかテスト"""
    non_existent_file = "/path/to/non_existent_file.txt"
    result = fileoperations.open_file_in_default_app(non_existent_file)
    assert result is False
    mock_logger_config.assert_called_once_with('warning', f"ファイル '{non_existent_file}' が見つかりません。")

def test_open_file_in_default_app_exception(dummy_file, mock_logger_config):
    """ファイルを開く処理中に例外が発生した場合にFalseを返すかテスト"""
    with patch('sys.platform', 'win32'):
        with patch('os.startfile', side_effect=Exception("Access denied")):
            result = fileoperations.open_file_in_default_app(dummy_file)
            assert result is False
            mock_logger_config.assert_called_once_with('error', f"ファイル '{dummy_file}' を開けませんでした: Access denied", exc_info=True)

