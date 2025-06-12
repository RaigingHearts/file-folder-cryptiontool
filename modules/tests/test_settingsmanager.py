# pythonapplicationbase\modules\tests\test_settings_manager.py

import json
import os
import sys
from unittest.mock import MagicMock, call, mock_open, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_settings_manager.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールと依存モジュールをインポート
import appconfig
# from modules import securedata  # settingsmanagerがcheck_appdata_pathで依存 -> securedataのcheck_appdata_pathは不要になった
from modules import settingsmanager

# テスト用のAppdataディレクトリと設定ファイルパスを設定
TEST_APPDATA_DIR = os.path.join(project_root_for_import, "test_appdata_settings")
TEST_SETTINGS_FILE_PATH = os.path.join(TEST_APPDATA_DIR, "test_settings.json")

@pytest.fixture(autouse=True)
def setup_teardown_settings():
    """テストごとにappconfigのパスとディレクトリをリセットするフィクスチャ"""
    original_appdata_dirpath = appconfig.APPDATA_DIRPATH
    original_settings_file_path = appconfig.SETTINGS_FILEPATH
    original_appdata_dirname = appconfig.APPDATA_DIRNAME # dirnameもモックする
    
    # Appconfigのパスをテスト用に設定
    appconfig.APPDATA_DIRPATH = TEST_APPDATA_DIR
    appconfig.SETTINGS_FILEPATH = TEST_SETTINGS_FILE_PATH
    appconfig.APPDATA_DIRNAME = os.path.basename(TEST_APPDATA_DIR) # dirnameもテスト用にする

    # テスト用ディレクトリが存在しない場合は作成 (フィクスチャの範囲外で作成されるため、モックの影響を受けない)
    if not os.path.exists(TEST_APPDATA_DIR):
        os.makedirs(TEST_APPDATA_DIR, exist_ok=True) # exist_ok=True で既存でもエラーにならないように

    # 既存の設定ファイルをクリア
    if os.path.exists(TEST_SETTINGS_FILE_PATH):
        os.remove(TEST_SETTINGS_FILE_PATH)

    yield # テスト実行

    # テスト後に元の設定に戻す
    appconfig.APPDATA_DIRPATH = original_appdata_dirpath
    appconfig.SETTINGS_FILEPATH = original_settings_file_path
    appconfig.APPDATA_DIRNAME = original_appdata_dirname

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

# settingsmanager.check_appdata_path をモックするフィクスチャを追加
@pytest.fixture
def mock_settingsmanager_check_appdata_path():
    with patch('modules.settingsmanager.check_appdata_path') as mock_check:
        # デフォルトで成功を返すように設定
        mock_check.return_value = True 
        yield mock_check

@patch('builtins.open', new_callable=mock_open)
@patch('json.dump')
def test_save_settings_success(mock_json_dump, mock_file_open, mock_logmessages_log_handling, mock_settingsmanager_check_appdata_path):
    """save_settingsが設定をJSONファイルに正しく保存するかテスト"""
    test_settings = {"key": "value", "number": 123}
    
    settingsmanager.save_settings(test_settings)
    
    # settingsmanager.check_appdata_path が呼ばれたことをアサート
    mock_settingsmanager_check_appdata_path.assert_called_once()
    mock_file_open.assert_called_once_with(appconfig.SETTINGS_FILEPATH, 'w', encoding='utf-8')
    mock_json_dump.assert_called_once_with(test_settings, mock_file_open(), indent=4, ensure_ascii=False)
    mock_logmessages_log_handling.assert_called_once_with('info', f"設定が '{appconfig.SETTINGS_FILENAME}' に保存されました。")

@patch('builtins.open', new_callable=mock_open)
@patch('json.dump', side_effect=IOError("Permission denied"))
def test_save_settings_io_error(mock_json_dump, mock_file_open, mock_logmessages_log_handling, mock_settingsmanager_check_appdata_path):
    """save_settingsがIOErrorを適切に処理するかテスト"""
    test_settings = {"key": "value", "number": 123}
    
    settingsmanager.save_settings(test_settings)
    
    mock_settingsmanager_check_appdata_path.assert_called_once()
    mock_file_open.assert_called_once_with(appconfig.SETTINGS_FILEPATH, 'w', encoding='utf-8')
    mock_json_dump.assert_called_once_with(test_settings, mock_file_open(), indent=4, ensure_ascii=False)
    mock_logmessages_log_handling.assert_called_once_with('error', f"設定ファイルの保存中にエラーが発生しました: Permission denied", exc_info=True)

@patch('os.path.exists', return_value=False)
def test_load_settings_not_exists(mock_exists, mock_logmessages_log_handling, mock_settingsmanager_check_appdata_path):
    """load_settingsがファイルが存在しない場合にデフォルト設定を返すかテスト"""
    loaded_settings = settingsmanager.load_settings()
    assert loaded_settings == appconfig.DEFAULT_SETTINGS
    mock_settingsmanager_check_appdata_path.assert_called_once() # check_appdata_path が True を返すと仮定
    mock_exists.assert_called_once_with(appconfig.SETTINGS_FILEPATH)
    mock_logmessages_log_handling.assert_called_once_with('warning', f"設定ファイル '{appconfig.SETTINGS_FILENAME}' が見つかりません。デフォルト設定をロードします。")

@patch('builtins.open', new_callable=mock_open)
@patch('json.load')
@patch('os.path.exists', return_value=True)
def test_load_settings_success(mock_exists, mock_json_load, mock_file_open, mock_logmessages_log_handling, mock_settingsmanager_check_appdata_path):
    """load_settingsが設定をJSONファイルから正しく読み込むかテスト"""
    test_settings = {"test_key": "test_value", "number": 456}
    mock_json_load.return_value = test_settings # json.loadの戻り値を設定
    
    loaded_settings = settingsmanager.load_settings()
    assert loaded_settings == test_settings
    mock_settingsmanager_check_appdata_path.assert_called_once()
    mock_exists.assert_called_once_with(appconfig.SETTINGS_FILEPATH)
    mock_file_open.assert_called_once_with(appconfig.SETTINGS_FILEPATH, 'r', encoding='utf-8')
    mock_json_load.assert_called_once_with(mock_file_open())
    mock_logmessages_log_handling.assert_called_once_with('info', f"設定が '{appconfig.SETTINGS_FILENAME}' から読み込まれました。")

@patch('builtins.open', new_callable=mock_open)
@patch('json.load', side_effect=json.JSONDecodeError("Expecting value", "", 0))
@patch('os.path.exists', return_value=True)
def test_load_settings_json_decode_error(mock_exists, mock_json_load, mock_file_open, mock_logmessages_log_handling, mock_settingsmanager_check_appdata_path):
    """load_settingsがJSONDecodeErrorを適切に処理するかテスト"""
    loaded_settings = settingsmanager.load_settings()
    assert loaded_settings == appconfig.DEFAULT_SETTINGS
    mock_settingsmanager_check_appdata_path.assert_called_once()
    mock_exists.assert_called_once_with(appconfig.SETTINGS_FILEPATH)
    mock_file_open.assert_called_once_with(appconfig.SETTINGS_FILEPATH, 'r', encoding='utf-8')
    mock_json_load.assert_called_once_with(mock_file_open())
    mock_logmessages_log_handling.assert_called_once_with('error', "設定ファイルの読み込み中にエラーが発生しました（JSON形式が無効です）: Expecting value: line 1 column 1 (char 0)", exc_info=True)

@patch('builtins.open', new_callable=mock_open)
@patch('os.path.exists', return_value=True)
@patch('json.load', side_effect=IOError("Disk full"))
def test_load_settings_io_error(mock_json_load, mock_exists, mock_file_open, mock_logmessages_log_handling, mock_settingsmanager_check_appdata_path):
    """load_settingsがIOErrorを適切に処理するかテスト"""
    loaded_settings = settingsmanager.load_settings()
    assert loaded_settings == appconfig.DEFAULT_SETTINGS
    mock_settingsmanager_check_appdata_path.assert_called_once()
    mock_exists.assert_called_once_with(appconfig.SETTINGS_FILEPATH)
    mock_file_open.assert_called_once_with(appconfig.SETTINGS_FILEPATH, 'r', encoding='utf-8')
    mock_json_load.assert_called_once_with(mock_file_open())
    mock_logmessages_log_handling.assert_called_once_with('error', "設定ファイルの読み込み中にエラーが発生しました: Disk full", exc_info=True)


# check_appdata_path の単体テストを追加

@patch('os.makedirs')
@patch('os.path.exists', return_value=False)
def test_check_appdata_path_creates_dir(mock_exists, mock_makedirs, mock_logmessages_log_handling):
    """check_appdata_pathがディレクトリを作成し、成功を返すかテスト"""
    result = settingsmanager.check_appdata_path()
    assert result is True
    mock_exists.assert_called_once_with(appconfig.APPDATA_DIRPATH)
    mock_makedirs.assert_called_once_with(appconfig.APPDATA_DIRPATH)
    mock_logmessages_log_handling.assert_called_once_with('info', f"アプリケーションデータディレクトリ '{appconfig.APPDATA_DIRNAME}' を作成しました。")

@patch('os.makedirs', side_effect=OSError("Permission denied"))
@patch('os.path.exists', return_value=False)
def test_check_appdata_path_creation_fails(mock_exists, mock_makedirs, mock_logmessages_log_handling):
    """check_appdata_pathがディレクトリ作成に失敗し、Falseを返すかテスト"""
    result = settingsmanager.check_appdata_path()
    assert result is False
    mock_exists.assert_called_once_with(appconfig.APPDATA_DIRPATH)
    mock_makedirs.assert_called_once_with(appconfig.APPDATA_DIRPATH)
    mock_logmessages_log_handling.assert_called_once_with('error', f"アプリケーションデータディレクトリ '{appconfig.APPDATA_DIRNAME}' の作成中にエラーが発生しました: Permission denied", exc_info=True)

@patch('os.path.exists', return_value=True)
@patch('os.makedirs') # 呼び出されないことを確認するため
def test_check_appdata_path_exists(mock_makedirs, mock_exists, mock_logmessages_log_handling):
    """check_appdata_pathがディレクトリが既に存在する場合にTrueを返すかテスト"""
    result = settingsmanager.check_appdata_path()
    assert result is True
    mock_exists.assert_called_once_with(appconfig.APPDATA_DIRPATH)
    mock_makedirs.assert_not_called() # ディレクトリが既存の場合はmakedirsは呼ばれない
    mock_logmessages_log_handling.assert_not_called() # ログ出力もされない
