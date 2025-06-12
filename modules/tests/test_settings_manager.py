# file-folder-cryptiontool\modules\tests\test_settings_manager.py

import json
import os
import sys
from unittest.mock import MagicMock, mock_open, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_settings_manager.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールと依存モジュールをインポート
import appconfig
from modules import settings_manager

# テスト用のAppdataディレクトリと設定ファイルパスを設定
TEST_APPDATA_DIR = os.path.join(project_root_for_import, "test_appdata_settings")
TEST_SETTINGS_FILE_PATH = os.path.join(TEST_APPDATA_DIR, "test_settings.json")

@pytest.fixture(autouse=True)
def setup_teardown_settings():
    """テストごとにappconfigのパスとディレクトリをリセットするフィクスチャ"""
    original_appdata_dir = appconfig.APPDATA_DIR
    original_settings_file_path = appconfig.SETTINGS_FILE_PATH
    appconfig.APPDATA_DIR = TEST_APPDATA_DIR
    appconfig.SETTINGS_FILE_PATH = TEST_SETTINGS_FILE_PATH

    # テスト用ディレクトリが存在する場合は削除、なければ作成
    if os.path.exists(TEST_APPDATA_DIR):
        import shutil
        shutil.rmtree(TEST_APPDATA_DIR)
    os.makedirs(TEST_APPDATA_DIR)

    yield # テスト実行

    # テスト後のクリーンアップ
    if os.path.exists(TEST_APPDATA_DIR):
        import shutil
        shutil.rmtree(TEST_APPDATA_DIR)

    # appconfigのパスを元に戻す
    appconfig.APPDATA_DIR = original_appdata_dir
    appconfig.SETTINGS_FILE_PATH = original_settings_file_path

# loggerconfigのモック
@pytest.fixture(autouse=True)
def mock_logger_config():
    with patch('modules.settings_manager._get_logger_config_log_message') as mock_get_log_message:
        mock_log_message = MagicMock()
        mock_get_log_message.return_value = mock_log_message
        yield mock_log_message

def test_check_appdata_path_creates_dir(mock_logger_config):
    """check_appdata_pathがディレクトリを作成するかテスト"""
    if os.path.exists(TEST_APPDATA_DIR):
        os.rmdir(TEST_APPDATA_DIR) # 確実に存在しない状態にする
    
    settings_manager.check_appdata_path()
    assert os.path.exists(TEST_APPDATA_DIR)
    mock_logger_config.assert_called_with('info', f"{appconfig.APPDATA_FOLDER_NAME} を作成しました。")

def test_check_appdata_path_dir_exists(mock_logger_config):
    """check_appdata_pathがディレクトリが既に存在する場合にログを記録するかテスト"""
    # setup_teardown_settingsフィクスチャがディレクトリを作成済み
    settings_manager.check_appdata_path()
    assert os.path.exists(TEST_APPDATA_DIR)
    mock_logger_config.assert_called_with('info', f"{appconfig.APPDATA_FOLDER_NAME} はすでに存在します。")

def test_save_settings_success(mock_logger_config):
    """save_settingsが設定をJSONファイルに保存するかテスト"""
    test_settings = {"key1": "value1", "key2": 123}
    settings_manager.save_settings(test_settings)

    assert os.path.exists(TEST_SETTINGS_FILE_PATH)
    with open(TEST_SETTINGS_FILE_PATH, 'r', encoding='utf-8') as f:
        loaded_settings = json.load(f)
    assert loaded_settings == test_settings
    mock_logger_config.assert_called_with('info', f"設定が '{appconfig.SETTINGS_FILE_NAME}' に保存されました。")

@patch('builtins.open', new_callable=mock_open)
def test_save_settings_io_error(mock_file_open, mock_logger_config):
    """save_settingsがIOErrorを適切に処理するかテスト"""
    mock_file_open.side_effect = IOError("Permission denied")
    test_settings = {"key": "value"}
    settings_manager.save_settings(test_settings)
    mock_logger_config.assert_called_with('error', "設定ファイルの保存中にエラーが発生しました: Permission denied", exc_info=True)

def test_load_settings_file_not_found(mock_logger_config):
    """load_settingsがファイルが見つからない場合にデフォルト設定を返すかテスト"""
    if os.path.exists(TEST_SETTINGS_FILE_PATH):
        os.remove(TEST_SETTINGS_FILE_PATH) # 確実にファイルが存在しない状態にする

    loaded_settings = settings_manager.load_settings()
    assert loaded_settings == appconfig.DEFAULT_SETTINGS
    mock_logger_config.assert_called_with('warning', f"設定ファイル '{appconfig.SETTINGS_FILE_NAME}' が見つかりません。デフォルト設定をロードします。")

def test_load_settings_success(mock_logger_config):
    """load_settingsが設定をJSONファイルから正しく読み込むかテスト"""
    test_settings = {"test_key": "test_value", "number": 456}
    with open(TEST_SETTINGS_FILE_PATH, 'w', encoding='utf-8') as f:
        json.dump(test_settings, f)
    
    loaded_settings = settings_manager.load_settings()
    assert loaded_settings == test_settings
    mock_logger_config.assert_called_with('info', f"設定が '{appconfig.SETTINGS_FILE_NAME}' から読み込まれました。")

@patch('builtins.open', new_callable=mock_open)
def test_load_settings_json_decode_error(mock_file_open, mock_logger_config):
    """load_settingsがJSONDecodeErrorを適切に処理するかテスト"""
    mock_file_open.return_value.__enter__.return_value.read.return_value = "invalid json"
    
    loaded_settings = settings_manager.load_settings()
    assert loaded_settings == appconfig.DEFAULT_SETTINGS
    mock_logger_config.assert_called_with('error', "設定ファイルの読み込み中にエラーが発生しました（JSON形式が無効です）: Expecting value: line 1 column 1 (char 0)", exc_info=True)

@patch('builtins.open', new_callable=mock_open)
def test_load_settings_io_error(mock_file_open, mock_logger_config):
    """load_settingsがIOErrorを適切に処理するかテスト"""
    mock_file_open.side_effect = IOError("File corrupted")
    
    loaded_settings = settings_manager.load_settings()
    assert loaded_settings == appconfig.DEFAULT_SETTINGS
    mock_logger_config.assert_called_with('error', "設定ファイルの読み込み中にエラーが発生しました: File corrupted", exc_info=True)

