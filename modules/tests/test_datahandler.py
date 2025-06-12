# file-folder-cryptiontool\modules\tests\test_datahandler.py

import json
import os
import sys
from unittest.mock import MagicMock, mock_open, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_datahandler.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールをインポート
from modules import datahandler

# テスト用の出力ディレクトリを設定
TEST_OUTPUT_DIR = os.path.join(project_root_for_import, "test_output_datahandler")

@pytest.fixture(autouse=True)
def setup_teardown_datahandler():
    """テストごとにテスト用ディレクトリを作成/削除するフィクスチャ"""
    if os.path.exists(TEST_OUTPUT_DIR):
        import shutil
        shutil.rmtree(TEST_OUTPUT_DIR)
    os.makedirs(TEST_OUTPUT_DIR)

    yield # テスト実行

    if os.path.exists(TEST_OUTPUT_DIR):
        import shutil
        shutil.rmtree(TEST_OUTPUT_DIR)

# loggerconfigのモック
@pytest.fixture(autouse=True)
def mock_logger_config():
    with patch('modules.datahandler._get_logger_config_log_message') as mock_get_log_message:
        mock_log_message = MagicMock()
        mock_get_log_message.return_value = mock_log_message
        yield mock_log_message

def test_save_json_to_file_success_with_output_dir(mock_logger_config):
    """指定された出力ディレクトリにJSONファイルを保存できるかテスト"""
    test_data = {"name": "Test", "value": 123, "list": [1, 2, 3]}
    filename = "test_data.json"
    
    result = datahandler.save_json_to_file(test_data, filename, output_dir=TEST_OUTPUT_DIR)
    
    assert result is True
    file_path = os.path.join(TEST_OUTPUT_DIR, filename)
    assert os.path.exists(file_path)
    
    with open(file_path, 'r', encoding='utf-8') as f:
        loaded_data = json.load(f)
    assert loaded_data == test_data
    mock_logger_config.assert_any_call('info', f"出力ディレクトリ '{TEST_OUTPUT_DIR}' を作成しました。")
    mock_logger_config.assert_called_with('info', f"JSONデータが '{file_path}' に保存されました。")

def test_save_json_to_file_success_no_output_dir(mock_logger_config):
    """output_dirがNoneの場合に、実行スクリプトのディレクトリにJSONファイルを保存できるかテスト"""
    test_data = {"item": "apple", "count": 10}
    filename = "another_test_data.json"
    
    # 実行スクリプトのディレクトリをモック
    with patch('os.path.abspath', return_value=os.path.join(TEST_OUTPUT_DIR, 'dummy_script.py')):
        result = datahandler.save_json_to_file(test_data, filename)
    
    assert result is True
    file_path = os.path.join(TEST_OUTPUT_DIR, filename)
    assert os.path.exists(file_path)
    
    with open(file_path, 'r', encoding='utf-8') as f:
        loaded_data = json.load(f)
    assert loaded_data == test_data
    mock_logger_config.assert_called_with('info', f"JSONデータが '{file_path}' に保存されました。")

@patch('os.makedirs', side_effect=OSError("Permission denied"))
def test_save_json_to_file_dir_creation_failure(mock_makedirs, mock_logger_config):
    """ディレクトリ作成失敗時にFalseを返すかテスト"""
    test_data = {"key": "value"}
    filename = "fail.json"
    
    result = datahandler.save_json_to_file(test_data, filename, output_dir="/nonexistent_permission_denied_dir")
    
    assert result is False
    mock_makedirs.assert_called_once()
    mock_logger_config.assert_called_with('error', "ディレクトリ '/nonexistent_permission_denied_dir' の作成中にエラーが発生しました: Permission denied", exc_info=True)

@patch('builtins.open', new_callable=mock_open)
def test_save_json_to_file_io_error(mock_file_open, mock_logger_config):
    """IOError発生時にFalseを返すかテスト"""
    mock_file_open.side_effect = IOError("Disk full")
    test_data = {"key": "value"}
    filename = "io_error.json"
    
    result = datahandler.save_json_to_file(test_data, filename, output_dir=TEST_OUTPUT_DIR)
    
    assert result is False
    mock_logger_config.assert_called_with('error', "JSONファイルの保存中にエラーが発生しました: Disk full", exc_info=True)

@patch('builtins.open', new_callable=mock_open)
def test_save_json_to_file_general_exception(mock_file_open, mock_logger_config):
    """その他の予期せぬエラー発生時にFalseを返すかテスト"""
    mock_file_open.side_effect = Exception("Unexpected error")
    test_data = {"key": "value"}
    filename = "general_error.json"
    
    result = datahandler.save_json_to_file(test_data, filename, output_dir=TEST_OUTPUT_DIR)
    
    assert result is False
    mock_logger_config.assert_called_with('error', "JSONファイルの保存中に予期せぬエラーが発生しました: Unexpected error", exc_info=True)

