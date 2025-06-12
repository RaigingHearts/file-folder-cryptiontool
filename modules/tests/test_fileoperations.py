# pythonapplicationbase\modules\tests\test_fileoperations.py

import os
import sys
from unittest.mock import MagicMock, call, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_fileoperations.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールをインポート
from modules import fileoperations, logmessages  # logmessages を追加


@pytest.fixture(autouse=True)
def mock_logger_config(mocker):
    """logmessages._get_logmessages_log_handling をモックするフィクスチャ"""
    mock_log_message = mocker.MagicMock()
    mocker.patch('modules.logmessages._get_logmessages_log_handling', return_value=mock_log_message)
    return mock_log_message

# 一時ファイル作成フィクスチャ
@pytest.fixture
def temp_file(tmp_path):
    file_path = tmp_path / "test_file.txt"
    file_path.write_text("Hello, World!")
    return str(file_path)

# --- テストケース ---

@patch('os.startfile')
def test_open_file_windows(mock_startfile, temp_file, mock_logger_config):
    """Windows環境でファイルが正しく開かれるかテスト"""
    with patch('sys.platform', 'win32'):
        result = fileoperations.open_file_in_default_app(temp_file)
        mock_startfile.assert_called_once_with(temp_file)
        assert result is True
        mock_logger_config.assert_called_once_with('info', f"ファイル '{temp_file}' をデフォルトアプリケーションで開きました。")

@patch('os.system')
def test_open_file_macos(mock_system, temp_file, mock_logger_config):
    """macOS環境でファイルが正しく開かれるかテスト"""
    with patch('sys.platform', 'darwin'):
        result = fileoperations.open_file_in_default_app(temp_file)
        mock_system.assert_called_once_with(f"open {temp_file}")
        assert result is True
        mock_logger_config.assert_called_once_with('info', f"ファイル '{temp_file}' をデフォルトアプリケーションで開きました。")

@patch('os.system')
def test_open_file_linux(mock_system, temp_file, mock_logger_config):
    """Linux環境でファイルが正しく開かれるかテスト"""
    with patch('sys.platform', 'linux'):
        result = fileoperations.open_file_in_default_app(temp_file)
        mock_system.assert_called_once_with(f"xdg-open {temp_file}")
        assert result is True
        mock_logger_config.assert_called_once_with('info', f"ファイル '{temp_file}' をデフォルトアプリケーションで開きました。")

@patch('os.system', side_effect=Exception("Command not found"))
def test_open_file_command_not_found(mock_system, temp_file, mock_logger_config):
    """コマンドが見つからない場合にFalseを返し、エラーをログに記録するかテスト"""
    with patch('sys.platform', 'linux'):  # macOSまたはLinuxでテスト
        result = fileoperations.open_file_in_default_app(temp_file)
        assert result is False
        mock_logger_config.assert_called_once_with(
            'error',
            f"ファイル '{temp_file}' を開けませんでした: Command not found",
            exc_info=True
        )

@patch('os.startfile', side_effect=Exception("Unknown error"))
def test_open_file_general_error(mock_startfile, temp_file, mock_logger_config):
    """その他の例外が発生した場合にFalseを返し、エラーをログに記録するかテスト"""
    with patch('sys.platform', 'win32'):  # Windowsでテスト
        result = fileoperations.open_file_in_default_app(temp_file)
        assert result is False
        mock_logger_config.assert_called_once_with(
            'error',
            f"ファイル '{temp_file}' を開けませんでした: Unknown error",
            exc_info=True
        )

def test_open_file_non_existent_file(mock_logger_config):
    """存在しないファイルを指定した場合にFalseを返し、警告をログに記録するかテスト"""
    non_existent_file = "non_existent.txt"
    result = fileoperations.open_file_in_default_app(non_existent_file)
    assert result is False
    mock_logger_config.assert_called_once_with(
        'warning',
        f"ファイル '{non_existent_file}' が見つかりません。"
    )