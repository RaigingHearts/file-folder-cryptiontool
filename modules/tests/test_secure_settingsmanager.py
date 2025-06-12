# pythonapplicationbase\modules\tests\test_secure_settingsmanager.py

import json
import os
import sys
from unittest.mock import MagicMock, call, mock_open, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_secure_settingsmanager.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールと依存モジュールをインポート
import appconfig
# securedata は secure_settingsmanager が直接インポートしていないので不要
# from modules import securedata 
from modules import secure_settingsmanager

# テスト用のAppdataディレクトリとセキュア設定ファイルパスを設定
TEST_APPDATA_DIR = os.path.join(project_root_for_import, "test_appdata_secure_settings")
TEST_SECURE_SETTINGS_FILE_PATH = os.path.join(TEST_APPDATA_DIR, "test_secure_settings.json")
# 暗号化キーのパスは secure_settingsmanager が直接扱わないため不要
# TEST_ENCRYPTION_KEY_FILE_PATH = os.path.join(TEST_APPDATA_DIR, "test_enc.key")


@pytest.fixture(autouse=True)
def setup_teardown_secure_settings():
    """テストごとにappconfigのパスとディレクトリをリセットするフィクスチャ"""
    original_appdata_dir = appconfig.APPDATA_DIRPATH
    original_secure_settings_file_path = appconfig.SECURESETTINGS_FILEPATH
    # original_encryption_key_file_path は secure_settingsmanager が直接扱わないため不要
    # original_encryption_key_file_path = appconfig.ENCRYPTIONKEY_FILEPATH

    appconfig.APPDATA_DIRPATH = TEST_APPDATA_DIR
    appconfig.SECURESETTINGS_FILEPATH = TEST_SECURE_SETTINGS_FILE_PATH
    # appconfig.ENCRYPTIONKEY_FILEPATH は secure_settingsmanager が直接扱わないため不要
    # appconfig.ENCRYPTIONKEY_FILEPATH = TEST_ENCRYPTION_KEY_FILE_PATH

    # テスト用ディレクトリが存在しない場合は作成 (ただし、以下のモックで実作成は防がれる)
    if not os.path.exists(TEST_APPDATA_DIR):
        os.makedirs(TEST_APPDATA_DIR, exist_ok=True) # exist_ok=True を追加

    # 既存のセキュア設定ファイルをクリア
    if os.path.exists(TEST_SECURE_SETTINGS_FILE_PATH):
        os.remove(TEST_SECURE_SETTINGS_FILE_PATH)
    # 既存の暗号化キーファイルをクリア (secure_settingsmanagerが直接扱わないため不要)
    # if os.path.exists(TEST_ENCRYPTION_KEY_FILE_PATH):
    #     os.remove(TEST_ENCRYPTION_KEY_FILE_PATH)

    yield # テスト実行

    # テスト後に元の設定に戻す
    appconfig.APPDATA_DIRPATH = original_appdata_dir
    appconfig.SECURESETTINGS_FILEPATH = original_secure_settings_file_path
    # appconfig.ENCRYPTIONKEY_FILEPATH = original_encryption_key_file_path

    # テスト用ディレクトリをクリーンアップ
    if os.path.exists(TEST_APPDATA_DIR):
        import shutil
        shutil.rmtree(TEST_APPDATA_DIR)

# logmessagesモジュールの_get_logmessages_log_handling関数をモック
@pytest.fixture(autouse=True)
def mock_logmessages_log_handling():
    with patch('modules.logmessages._get_logmessages_log_handling') as mock_get_log_handling:
        mock_log_message = MagicMock()
        mock_get_log_handling.return_value = mock_log_message
        yield mock_log_message

# secure_settingsmanager.py の check_appdata_path をモックする
@pytest.fixture(autouse=True)
def mock_secure_settingsmanager_check_appdata_path():
    # secure_settingsmanager.py 内の check_appdata_path をモックする
    with patch('modules.secure_settingsmanager.check_appdata_path') as mock_check:
        # デフォルトで成功したと見せかける (ただし、この関数は戻り値がないため、呼び出しをアサートするのみ)
        mock_check.return_value = None # check_appdata_path は現在戻り値がないためNoneでOK
        yield mock_check

@patch('builtins.open', new_callable=mock_open)
@patch('json.dump')
def test_save_secure_settings_success(mock_json_dump, mock_file_open, mock_logmessages_log_handling, mock_secure_settingsmanager_check_appdata_path):
    """save_secure_settingsが設定をJSONファイルに正しく保存するかテスト"""
    test_settings = {"api_key": "encrypted_value"}
    
    secure_settingsmanager.save_secure_settings(test_settings)
    
    mock_secure_settingsmanager_check_appdata_path.assert_called_once()
    mock_file_open.assert_called_once_with(appconfig.SECURESETTINGS_FILEPATH, 'w', encoding='utf-8')
    mock_json_dump.assert_called_once_with(test_settings, mock_file_open(), indent=4, ensure_ascii=False)
    mock_logmessages_log_handling.assert_called_once_with('info', f"セキュアな設定が '{appconfig.SECURESETTINGS_FILENAME}' に保存されました。")

@patch('builtins.open', new_callable=mock_open)
@patch('json.dump', side_effect=IOError("Permission denied"))
def test_save_secure_settings_io_error(mock_json_dump, mock_file_open, mock_logmessages_log_handling, mock_secure_settingsmanager_check_appdata_path):
    """save_secure_settingsがIOErrorを適切に処理するかテスト"""
    test_settings = {"api_key": "encrypted_value"}
    
    secure_settingsmanager.save_secure_settings(test_settings)
    
    mock_secure_settingsmanager_check_appdata_path.assert_called_once()
    mock_file_open.assert_called_once_with(appconfig.SECURESETTINGS_FILEPATH, 'w', encoding='utf-8')
    mock_json_dump.assert_called_once_with(test_settings, mock_file_open(), indent=4, ensure_ascii=False)
    mock_logmessages_log_handling.assert_called_once_with('error', f"セキュアな設定ファイルの保存中にエラーが発生しました: Permission denied", exc_info=True)


@patch('os.path.exists', return_value=False)
def test_load_secure_settings_not_exists(mock_exists, mock_logmessages_log_handling, mock_secure_settingsmanager_check_appdata_path):
    """load_secure_settingsがファイルが存在しない場合にデフォルト設定を返すかテスト"""
    loaded_settings = secure_settingsmanager.load_secure_settings()
    # appconfig.SECUREDEFAULT_SETTINGS の内容を期待
    assert loaded_settings == appconfig.SECUREDEFAULT_SETTINGS.copy()
    mock_secure_settingsmanager_check_appdata_path.assert_called_once()
    mock_exists.assert_called_once_with(appconfig.SECURESETTINGS_FILEPATH)
    mock_logmessages_log_handling.assert_called_once_with('warning', f"セキュアな設定ファイル '{appconfig.SECURESETTINGS_FILENAME}' が見つかりません。デフォルト設定をロードします。")

@patch('builtins.open', new_callable=mock_open)
@patch('json.load', return_value={"api_key": "encrypted_value"})
@patch('os.path.exists', return_value=True)
def test_load_secure_settings_success(mock_exists, mock_json_load, mock_file_open, mock_logmessages_log_handling, mock_secure_settingsmanager_check_appdata_path):
    """load_secure_settingsが設定をJSONファイルから正しく読み込むかテスト"""
    test_settings = {"api_key": "encrypted_value"}
    mock_json_load.return_value = test_settings # json.loadの戻り値を設定

    loaded_settings = secure_settingsmanager.load_secure_settings()
    assert loaded_settings == test_settings
    mock_secure_settingsmanager_check_appdata_path.assert_called_once()
    mock_exists.assert_called_once_with(appconfig.SECURESETTINGS_FILEPATH)
    mock_file_open.assert_called_once_with(appconfig.SECURESETTINGS_FILEPATH, 'r', encoding='utf-8')
    mock_json_load.assert_called_once_with(mock_file_open())
    mock_logmessages_log_handling.assert_called_once_with('info', f"セキュアな設定が '{appconfig.SECURESETTINGS_FILENAME}' から読み込まれました。")

@patch('builtins.open', new_callable=mock_open)
@patch('json.load', side_effect=json.JSONDecodeError("Expecting value", "", 0))
@patch('os.path.exists', return_value=True)
def test_load_secure_settings_json_decode_error(mock_exists, mock_json_load, mock_file_open, mock_logmessages_log_handling, mock_secure_settingsmanager_check_appdata_path):
    """load_secure_settingsがJSONDecodeErrorを適切に処理し、デフォルト設定を返すかテスト"""
    loaded_settings = secure_settingsmanager.load_secure_settings()
    # appconfig.SECUREDEFAULT_SETTINGS の内容を期待
    assert loaded_settings == appconfig.SECUREDEFAULT_SETTINGS.copy()
    mock_secure_settingsmanager_check_appdata_path.assert_called_once()
    mock_exists.assert_called_once_with(appconfig.SECURESETTINGS_FILEPATH)
    mock_file_open.assert_called_once_with(appconfig.SECURESETTINGS_FILEPATH, 'r', encoding='utf-8')
    mock_json_load.assert_called_once_with(mock_file_open())
    mock_logmessages_log_handling.assert_called_once_with('error', "セキュアな設定ファイルの読み込み中にエラーが発生しました（JSON形式が無効です）: Expecting value: line 1 column 1 (char 0)", exc_info=True)

@patch('builtins.open', new_callable=mock_open)
@patch('os.path.exists', return_value=True)
@patch('json.load', side_effect=IOError("Disk full"))
def test_load_secure_settings_io_error(mock_json_load, mock_exists, mock_file_open, mock_logmessages_log_handling, mock_secure_settingsmanager_check_appdata_path):
    """load_secure_settingsがIOErrorを適切に処理し、デフォルト設定を返すかテスト"""
    loaded_settings = secure_settingsmanager.load_secure_settings()
    # appconfig.SECUREDEFAULT_SETTINGS の内容を期待
    assert loaded_settings == appconfig.SECUREDEFAULT_SETTINGS.copy()
    mock_secure_settingsmanager_check_appdata_path.assert_called_once()
    mock_exists.assert_called_once_with(appconfig.SECURESETTINGS_FILEPATH)
    mock_file_open.assert_called_once_with(appconfig.SECURESETTINGS_FILEPATH, 'r', encoding='utf-8')
    mock_json_load.assert_called_once_with(mock_file_open())
    mock_logmessages_log_handling.assert_called_once_with('error', "セキュアな設定ファイルの読み込み中にエラーが発生しました: Disk full", exc_info=True)
    