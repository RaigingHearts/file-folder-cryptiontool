# file-folder-cryptiontool\modules\tests\test_appsettings.py

import os
import sys
import tkinter as tk
from unittest.mock import MagicMock, call, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_appsettings.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールと依存モジュールをインポート
import appconfig
from modules import (appsettings, notifications, secure_settings_manager,
                     securedata)

# テスト用のAppdataディレクトリとセキュア設定ファイルパスを設定
TEST_APPDATA_DIR = os.path.join(project_root_for_import, "test_appdata_appsettings")
TEST_SECURE_SETTINGS_FILE_PATH = os.path.join(TEST_APPDATA_DIR, "test_secure_settings.json")
TEST_ENCRYPTION_KEY_FILE_PATH = os.path.join(TEST_APPDATA_DIR, "test_enc.key")

@pytest.fixture(autouse=True)
def setup_teardown_appsettings():
    """テストごとにappconfigのパスとディレクトリをリセットするフィクスチャ"""
    original_appdata_dir = appconfig.APPDATA_DIR
    original_secure_settings_file_path = appconfig.SECURE_SETTINGS_FILE_PATH
    original_encryption_key_file_path = appconfig.ENCRYPTION_KEY_FILE_PATH

    appconfig.APPDATA_DIR = TEST_APPDATA_DIR
    appconfig.SECURE_SETTINGS_FILE_PATH = TEST_SECURE_SETTINGS_FILE_PATH
    appconfig.ENCRYPTION_KEY_FILE_PATH = TEST_ENCRYPTION_KEY_FILE_PATH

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
    appconfig.SECURE_SETTINGS_FILE_PATH = original_secure_settings_file_path
    appconfig.ENCRYPTION_KEY_FILE_PATH = original_encryption_key_file_path

# loggerconfigのモック
@pytest.fixture(autouse=True)
def mock_logger_config():
    with patch('modules.appsettings._get_logger_config_log_message') as mock_get_log_message:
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

@patch('modules.notifications.ask_string', return_value="new_api_key_from_dialog")
@patch('modules.securedata.encrypt_api_key', return_value="encrypted_new_api_key")
@patch('modules.secure_settings_manager.save_secure_settings')
@patch('modules.notifications.show_info')
@patch('modules.notifications.show_warning')
@patch('modules.notifications.showerror')
@patch('modules.secure_settings_manager.load_secure_settings', return_value={}) # ファイルにキーがない状態
@patch('modules.securedata.decrypt_api_key', return_value=None) # ファイルからの復号化も失敗
def test_check_and_prompt_api_key_no_key_prompts_and_saves(
    mock_decrypt_api_key, mock_load_secure_settings, mock_showerror, mock_show_warning, mock_show_info,
    mock_save_secure_settings, mock_encrypt_api_key, mock_ask_string, mock_logger_config, mock_tk_root
):
    """
    APIキーがどこにもない場合に、ダイアログで入力を促し、暗号化して保存するフローをテスト。
    """
    result = appsettings.check_and_prompt_api_key(mock_tk_root)

    mock_load_secure_settings.assert_called_once()
    mock_decrypt_api_key.assert_not_called() # ファイルにキーがないので復号化は試みない
    mock_ask_string.assert_called_once_with(
        "APIキー入力", "APIキーを入力してください:", show='*', parent=mock_tk_root
    )
    mock_encrypt_api_key.assert_called_once_with("new_api_key_from_dialog")
    mock_save_secure_settings.assert_called_once_with({"api_key": "encrypted_new_api_key"})
    mock_show_info.assert_called_once_with("APIキー保存", "APIキーが安全に保存されました。", parent=mock_tk_root)
    assert result == "new_api_key_from_dialog"
    mock_logger_config.assert_has_calls([
        call('info', "暗号化されたAPIキーをファイルから読み込み、復号化を試みます。"), # load_secure_settingsからの戻り値が空なので、このログは出ないはずだが、load_secure_settingsが{}を返すため、decrypt_api_keyは呼ばれない。
        call('info', "新しいAPIキーが入力され、保存されました。")
    ])

@patch('modules.notifications.ask_string', return_value=None) # ユーザーがキャンセル
@patch('modules.secure_settings_manager.load_secure_settings', return_value={})
@patch('modules.securedata.decrypt_api_key', return_value=None)
@patch('modules.notifications.show_warning')
def test_check_and_prompt_api_key_user_cancels_input(
    mock_show_warning, mock_decrypt_api_key, mock_load_secure_settings, mock_ask_string, mock_logger_config, mock_tk_root
):
    """
    APIキー入力ダイアログでユーザーがキャンセルした場合のテスト。
    """
    result = appsettings.check_and_prompt_api_key(mock_tk_root)

    mock_load_secure_settings.assert_called_once()
    mock_ask_string.assert_called_once()
    mock_show_warning.assert_called_once_with("APIキーなし", "APIキーが入力されていません。機能が制限される可能性があります。", parent=mock_tk_root)
    assert result is None
    mock_logger_config.assert_has_calls([
        call('info', "暗号化されたAPIキーをファイルから読み込み、復号化を試みます。"),
        call('warning', "APIキーの入力がキャンセルされました。"),
        call('warning', "APIキーの入力がキャンセルされました。") # show_warningからもログが出る
    ])

@patch('modules.secure_settings_manager.load_secure_settings', return_value={"api_key": "encrypted_key_from_file"})
@patch('modules.securedata.decrypt_api_key', return_value="decrypted_api_key_from_file")
def test_check_and_prompt_api_key_loads_from_file(
    mock_decrypt_api_key, mock_load_secure_settings, mock_logger_config, mock_tk_root
):
    """
    ファイルに暗号化されたAPIキーがあり、それが正常に復号化される場合のテスト。
    """
    result = appsettings.check_and_prompt_api_key(mock_tk_root)

    mock_load_secure_settings.assert_called_once()
    mock_decrypt_api_key.assert_called_once_with("encrypted_key_from_file")
    assert result == "decrypted_api_key_from_file"
    mock_logger_config.assert_has_calls([
        call('info', "暗号化されたAPIキーをファイルから読み込み、復号化を試みます。"),
        call('info', "APIキーがファイルから正常に復号化されました。")
    ])

@patch('modules.secure_settings_manager.load_secure_settings', return_value={"api_key": "encrypted_key_from_file"})
@patch('modules.securedata.decrypt_api_key', return_value=None) # 復号化失敗
@patch('modules.notifications.showerror')
@patch('modules.notifications.ask_string', return_value="new_api_key_after_failure")
@patch('modules.securedata.encrypt_api_key', return_value="encrypted_new_api_key_after_failure")
@patch('modules.secure_settings_manager.save_secure_settings')
@patch('modules.notifications.show_info')
def test_check_and_prompt_api_key_decrypt_fails_then_prompts(
    mock_show_info, mock_save_secure_settings, mock_encrypt_api_key, mock_ask_string,
    mock_showerror, mock_decrypt_api_key, mock_load_secure_settings, mock_logger_config, mock_tk_root
):
    """
    ファイルからの復号化が失敗した場合に、ユーザーに再入力を促すテスト。
    """
    result = appsettings.check_and_prompt_api_key(mock_tk_root)

    mock_load_secure_settings.assert_called_once()
    mock_decrypt_api_key.assert_called_once_with("encrypted_key_from_file")
    mock_showerror.assert_called_once_with(
        "APIキー復号化エラー", "APIキーの復号化に失敗しました。キーが破損しているか、暗号化キーが変更された可能性があります。", parent=mock_tk_root
    )
    mock_ask_string.assert_called_once()
    mock_encrypt_api_key.assert_called_once_with("new_api_key_after_failure")
    mock_save_secure_settings.assert_called_once_with({"api_key": "encrypted_new_api_key_after_failure"})
    mock_show_info.assert_called_once()
    assert result == "new_api_key_after_failure"
    mock_logger_config.assert_has_calls([
        call('info', "暗号化されたAPIキーをファイルから読み込み、復号化を試みます。"),
        call('error', "APIキーの復号化失敗。ユーザーにエラーを通知しました。"),
        call('info', "新しいAPIキーが入力され、保存されました。")
    ])

def test_check_and_prompt_api_key_current_api_key_exists(mock_logger_config, mock_tk_root):
    """
    current_api_keyが既に存在する場合、それを優先して返すテスト。
    """
    existing_api_key = "current_valid_api_key"
    result = appsettings.check_and_prompt_api_key(mock_tk_root, current_api_key=existing_api_key)

    assert result == existing_api_key
    mock_logger_config.assert_called_once_with('info', "メモリ上のAPIキーを使用します。")

