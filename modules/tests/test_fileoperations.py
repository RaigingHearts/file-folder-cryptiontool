# pythonapplicationbase\modules\tests\test_fileoperations.py

import os
import sys

import pytest

# from unittest.mock import MagicMock, call, patch # pytest-mockを使用する場合、これらは直接必要ないことが多い


# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_fileoperations.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールをインポート
from modules import fileoperations, logmessages


@pytest.fixture(autouse=True)
def mock_logger_config(mocker):
    """logmessages._get_logmessages_log_handling をモックするフィクスチャ"""
    mock_log_message = mocker.MagicMock()
    # fileoperations.py のトップレベルで log_message が取得されるので、それをパッチする
    mocker.patch('modules.fileoperations.log_message', new=mock_log_message)
    return mock_log_message

# 一時ファイル作成フィクスチャ
@pytest.fixture
def temp_file(tmp_path):
    file_path = tmp_path / "test_file.txt"
    file_path.write_text("Hello, World!")
    return str(file_path)

# --- open_file_in_default_app 関数のテスト ---

# @patch('os.startfile') の代わりに mocker.patch を使用
def test_open_file_windows(temp_file, mock_logger_config, mocker):
    """Windows環境でファイルが正しく開かれるかテスト"""
    mocker.patch('sys.platform', 'win32')
    mock_startfile = mocker.patch('os.startfile')
    result = fileoperations.open_file_in_default_app(temp_file)
    mock_startfile.assert_called_once_with(temp_file)
    assert result is True
    mock_logger_config.assert_called_once_with('info', f"ファイル '{temp_file}' をデフォルトアプリケーションで開きました。")

# @patch('os.system') の代わりに mocker.patch を使用
def test_open_file_macos(temp_file, mock_logger_config, mocker):
    """macOS環境でファイルが正しく開かれるかテスト"""
    mocker.patch('sys.platform', 'darwin')
    mock_system = mocker.patch('os.system')
    result = fileoperations.open_file_in_default_app(temp_file)
    mock_system.assert_called_once_with(f"open {temp_file}")
    assert result is True
    mock_logger_config.assert_called_once_with('info', f"ファイル '{temp_file}' をデフォルトアプリケーションで開きました。")

# @patch('os.system') の代わりに mocker.patch を使用
def test_open_file_linux(temp_file, mock_logger_config, mocker):
    """Linux環境でファイルが正しく開かれるかテスト"""
    mocker.patch('sys.platform', 'linux')
    mock_system = mocker.patch('os.system')
    result = fileoperations.open_file_in_default_app(temp_file)
    mock_system.assert_called_once_with(f"xdg-open {temp_file}")
    assert result is True
    mock_logger_config.assert_called_once_with('info', f"ファイル '{temp_file}' をデフォルトアプリケーションで開きました。")

# @patch('os.system', side_effect=Exception("Command not found")) の代わりに mocker.patch を使用
def test_open_file_command_not_found(temp_file, mock_logger_config, mocker):
    """コマンドが見つからない場合にFalseを返し、エラーをログに記録するかテスト"""
    mocker.patch('sys.platform', 'linux')
    mocker.patch('os.system', side_effect=Exception("Command not found"))
    result = fileoperations.open_file_in_default_app(temp_file)
    assert result is False
    mock_logger_config.assert_called_once_with(
        'error',
        f"ファイル '{temp_file}' を開けませんでした: Command not found",
        exc_info=True
    )

# @patch('os.startfile', side_effect=Exception("Unknown error")) の代わりに mocker.patch を使用
def test_open_file_general_error(temp_file, mock_logger_config, mocker):
    """その他の例外が発生した場合にFalseを返し、エラーをログに記録するかテスト"""
    mocker.patch('sys.platform', 'win32')
    mocker.patch('os.startfile', side_effect=Exception("Unknown error"))
    result = fileoperations.open_file_in_default_app(temp_file)
    assert result is False
    mock_logger_config.assert_called_once_with(
        'error',
        f"ファイル '{temp_file}' を開けませんでした: Unknown error",
        exc_info=True
    )

def test_open_file_non_existent_file(mock_logger_config, mocker): # mockerを追加
    """存在しないファイルを指定した場合にFalseを返し、警告をログに記録するかテスト"""
    # os.path.existsをモックして、ファイルが存在しないようにする
    mocker.patch('os.path.exists', return_value=False)
    non_existent_file = "non_existent.txt"
    result = fileoperations.open_file_in_default_app(non_existent_file)
    assert result is False
    # エラーログが出力されることを確認
    mock_logger_config.assert_called_once_with(
        'warning',
        f"ファイル '{non_existent_file}' が見つかりません。"
    )

# --- get_files_in_directory 関数のテスト ---
def test_get_files_in_directory_empty_directory(tmp_path):
    """空のディレクトリからファイルを取得するテスト"""
    directory = tmp_path / "empty_dir"
    directory.mkdir()
    files = fileoperations.get_files_in_directory(str(directory))
    assert files == []

def test_get_files_in_directory_with_files(tmp_path):
    """ファイルを含むディレクトリからファイルを取得するテスト"""
    directory = tmp_path / "dir_with_files"
    directory.mkdir()
    (directory / "file1.txt").write_text("content1")
    (directory / "file2.txt").write_text("content2")
    
    files = fileoperations.get_files_in_directory(str(directory))
    expected_files = [
        str(directory / "file1.txt"),
        str(directory / "file2.txt")
    ]
    # ソートして比較することで、OSによる順序の違いを吸収
    assert sorted(files) == sorted(expected_files)

def test_get_files_in_directory_with_subdirectories(tmp_path):
    """サブディレクトリを含むディレクトリからファイルを取得するテスト（ファイルのみを返すことを確認）"""
    directory = tmp_path / "dir_with_subdirs"
    directory.mkdir()
    (directory / "fileA.txt").write_text("contentA")
    (directory / "subdir").mkdir()
    (directory / "subdir" / "fileB.txt").write_text("contentB")

    files = fileoperations.get_files_in_directory(str(directory))
    expected_files = [
        str(directory / "fileA.txt")
    ]
    # fileoperations.py の修正により、fileB.txt は含まれないはず
    assert sorted(files) == sorted(expected_files)

def test_get_files_in_directory_non_existent_directory(mock_logger_config, mocker): # mocker を追加
    """存在しないディレクトリを指定した場合のテスト"""
    # os.path.isdirをモックして、ディレクトリが存在しないようにする
    mocker.patch('os.path.isdir', return_value=False)
    non_existent_dir = "/path/to/non_existent_dir"
    files = fileoperations.get_files_in_directory(non_existent_dir)
    assert files == []
    mock_logger_config.assert_called_once_with('error', f"ディレクトリ '{non_existent_dir}' が見つかりません。")

def test_get_files_in_directory_permission_error(tmp_path, mock_logger_config, mocker):
    """権限エラーが発生するディレクトリのテスト"""
    restricted_dir = tmp_path / "restricted_dir"
    restricted_dir.mkdir()
    
    # os.listdir をモックして PermissionError を発生させる
    mocker.patch('os.listdir', side_effect=PermissionError("Permission denied for test"))
    # os.path.isdir は True を返すようにしておく
    mocker.patch('os.path.isdir', return_value=True)
    
    files = fileoperations.get_files_in_directory(str(restricted_dir))
    assert files == []
    # エラーログが出力されることを確認
    mock_logger_config.assert_called_once_with(
        'error',
        f"ディレクトリ '{str(restricted_dir)}' のファイルをリストできませんでした: Permission denied for test",
        exc_info=True
    )
