# pythonapplicationbase\modules\tests\test_appsettings.py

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
from modules import (appsettings, logmessages,  # logmessages を追加
                     notifications, secure_settingsmanager, securedata)

# テスト用のAppdataディレクトリとセキュア設定ファイルパスを設定
TEST_APPDATA_DIR = os.path.join(project_root_for_import, "test_appdata_appsettings")
TEST_SECURE_SETTINGS_FILE_PATH = os.path.join(TEST_APPDATA_DIR, "test_secure_settings.json")
TEST_ENCRYPTION_KEY_FILE_PATH = os.path.join(TEST_APPDATA_DIR, "test_enc.key")

@pytest.fixture(autouse=True)
def setup_teardown_appsettings():
    """テストごとにappconfigのパスとディレクトリをリセットするフィクスチャ"""
    original_appdata_dir = appconfig.APPDATA_DIRPATH
    original_secure_settings_file_path = appconfig.SECURESETTINGS_FILEPATH
    original_encryption_key_file_path = appconfig.ENCRYPTIONKEY_FILEPATH

    appconfig.APPDATA_DIRPATH = TEST_APPDATA_DIR
    appconfig.SECURESETTINGS_FILEPATH = TEST_SECURE_SETTINGS_FILE_PATH
    appconfig.ENCRYPTIONKEY_FILEPATH = TEST_ENCRYPTION_KEY_FILE_PATH

    # テストディレクトリが存在すれば削除し、作成
    if os.path.exists(TEST_APPDATA_DIR):
        import shutil
        shutil.rmtree(TEST_APPDATA_DIR)
    os.makedirs(TEST_APPDATA_DIR)

    yield # テスト実行

    # テスト後に元のパスに戻し、テストディレクトリをクリーンアップ
    appconfig.APPDATA_DIRPATH = original_appdata_dir
    appconfig.SECURESETTINGS_FILEPATH = original_secure_settings_file_path
    appconfig.ENCRYPTIONKEY_FILEPATH = original_encryption_key_file_path
    if os.path.exists(TEST_APPDATA_DIR):
        import shutil
        shutil.rmtree(TEST_APPDATA_DIR)

@pytest.fixture
def mock_tk_root():
    """テスト用のTkinterルートウィンドウを作成し、テスト後に破棄するフィクスチャ"""
    # Tkinterのエラーを回避するため、tk.Tk()の代わりにMagicMockを使用
    mock_root = MagicMock(spec=tk.Tk)
    yield mock_root

@pytest.fixture(autouse=True)
def mock_logger_config():
    """logmessages._get_logmessages_log_handling をモックするフィクスチャ"""
    with patch('modules.logmessages._get_logmessages_log_handling') as mock_get_log_handling_func:
        mock_log_message = MagicMock()
        mock_get_log_handling_func.return_value = mock_log_message
        yield mock_log_message

# securedataモジュールの関数を個別のフィクスチャとしてモック
@pytest.fixture(autouse=True)
def mock_decrypt_api_key():
    with patch.object(securedata, 'decrypt_api_key', return_value="decrypted_key") as mock:
        yield mock

@pytest.fixture(autouse=True)
def mock_encrypt_api_key():
    with patch.object(securedata, 'encrypt_api_key', return_value="encrypted_key") as mock:
        yield mock

# notificationsモジュールの関数を個別のフィクスチャとしてモック
@pytest.fixture(autouse=True)
def mock_show_info():
    with patch.object(notifications, 'show_info') as mock:
        yield mock

@pytest.fixture(autouse=True)
def mock_show_warning():
    with patch.object(notifications, 'show_warning') as mock:
        yield mock

@pytest.fixture(autouse=True)
def mock_showerror():
    with patch.object(notifications, 'show_error') as mock:
        yield mock

@pytest.fixture(autouse=True)
def mock_ask_string():
    with patch.object(notifications, 'ask_string', return_value="new_api_key") as mock:
        yield mock

# secure_settingsmanagerモジュールの関数を個別のフィクスチャとしてモック
@pytest.fixture(autouse=True)
def mock_load_secure_settings():
    with patch.object(secure_settingsmanager, 'load_secure_settings', return_value={"api_key": "encrypted_key_from_file"}) as mock:
        yield mock

@pytest.fixture(autouse=True)
def mock_save_secure_settings():
    with patch.object(secure_settingsmanager, 'save_secure_settings') as mock:
        yield mock


# --- テストケース ---

def test_check_and_prompt_api_key_existing_valid_key(
    mock_show_info, mock_show_warning, mock_showerror, mock_ask_string,
    mock_decrypt_api_key, mock_encrypt_api_key, mock_load_secure_settings, mock_save_secure_settings, mock_logger_config, mock_tk_root
):
    """
    既存の有効なAPIキーがファイルから読み込まれ、復号化されるかテスト。
    """
    mock_load_secure_settings.return_value = {"api_key": "encrypted_key_from_file"}
    mock_decrypt_api_key.return_value = "valid_decrypted_key"

    result = appsettings.check_and_prompt_api_key(mock_tk_root)

    mock_load_secure_settings.assert_called_once()
    mock_decrypt_api_key.assert_called_once_with("encrypted_key_from_file")
    mock_show_info.assert_not_called()
    mock_show_warning.assert_not_called()
    mock_showerror.assert_not_called()
    mock_ask_string.assert_not_called()
    assert result == "valid_decrypted_key"
    mock_logger_config.assert_has_calls([
        call('info', "暗号化されたAPIキーをファイルから読み込み、復号化を試みます。"),
        call('info', "APIキーがファイルから正常に復号化されました。")
    ])

def test_check_and_prompt_api_key_no_existing_key_and_user_provides(
    mock_show_info, mock_show_warning, mock_showerror, mock_ask_string,
    mock_decrypt_api_key, mock_encrypt_api_key, mock_load_secure_settings, mock_save_secure_settings, mock_logger_config, mock_tk_root
):
    """
    APIキーがファイルに存在しない場合に、ユーザーが新しいキーを入力し、それが保存されるかテスト。
    """
    mock_load_secure_settings.return_value = {} # APIキーが存在しない状態
    mock_ask_string.return_value = "new_api_key_from_user" # _prompt_for_api_key からの返り値
    mock_encrypt_api_key.return_value = "encrypted_new_api_key"

    result = appsettings.check_and_prompt_api_key(mock_tk_root)

    mock_load_secure_settings.assert_called_once()
    mock_decrypt_api_key.assert_not_called() # 既存キーがないので復号化は呼ばれない
    mock_ask_string.assert_called_once_with("APIキー入力", "APIキーを入力してください:", show='*', parent=mock_tk_root) # _prompt_for_api_key が呼び出す
    mock_encrypt_api_key.assert_called_once_with("new_api_key_from_user")
    mock_save_secure_settings.assert_called_once_with({"api_key": "encrypted_new_api_key"})
    mock_show_info.assert_called_once_with("APIキー保存", "APIキーが安全に保存されました。", parent=mock_tk_root)
    assert result == "new_api_key_from_user"
    # appsettings.py の該当ログに合わせて修正 (新しいAPIキーが入力され、保存されました。)
    mock_logger_config.assert_has_calls([
        call('info', "新しいAPIキーが入力され、保存されました。")
    ])

def test_check_and_prompt_api_key_no_existing_key_and_user_cancels(
    mock_show_info, mock_show_warning, mock_showerror, mock_ask_string,
    mock_decrypt_api_key, mock_encrypt_api_key, mock_load_secure_settings, mock_save_secure_settings, mock_logger_config, mock_tk_root
):
    """
    APIキーがファイルに存在せず、ユーザーがプロンプトをキャンセルした場合にNoneが返されるかテスト。
    """
    mock_load_secure_settings.return_value = {} # APIキーが存在しない状態
    mock_ask_string.return_value = None # _prompt_for_api_key からの返り値 (ユーザーがキャンセル)

    result = appsettings.check_and_prompt_api_key(mock_tk_root)

    mock_load_secure_settings.assert_called_once()
    mock_ask_string.assert_called_once_with("APIキー入力", "APIキーを入力してください:", show='*', parent=mock_tk_root) # _prompt_for_api_key が呼び出す
    mock_encrypt_api_key.assert_not_called()
    mock_save_secure_settings.assert_not_called()
    mock_show_warning.assert_called_once_with("APIキーなし", "APIキーが入力されていません。機能が制限される可能性があります。", parent=mock_tk_root)
    assert result is None
    # _prompt_for_api_key で出力されるログのみをアサート
    mock_logger_config.assert_has_calls([
        call('warning', "APIキーの入力がキャンセルされました。")
    ])

def test_check_and_prompt_api_key_decryption_failure_then_user_provides(
    mock_show_info, mock_show_warning, mock_showerror, mock_ask_string,
    mock_decrypt_api_key, mock_encrypt_api_key, mock_load_secure_settings, mock_save_secure_settings, mock_logger_config, mock_tk_root
):
    """
    ファイルからの復号化が失敗した場合に、ユーザーに再入力を促し、新しいキーが保存されるかテスト。
    """
    mock_load_secure_settings.return_value = {"api_key": "encrypted_key_from_file"}
    mock_decrypt_api_key.return_value = None # 復号化失敗
    mock_ask_string.return_value = "new_api_key_after_failure" # _prompt_for_api_key からの返り値
    mock_encrypt_api_key.return_value = "encrypted_new_api_key_after_failure"

    result = appsettings.check_and_prompt_api_key(mock_tk_root)

    mock_load_secure_settings.assert_called_once()
    mock_decrypt_api_key.assert_called_once_with("encrypted_key_from_file")
    mock_showerror.assert_called_once_with(
        "APIキー復号化エラー", "APIキーの復号化に失敗しました。キーが破損しているか、暗号化キーが変更された可能性があります。", parent=mock_tk_root
    )
    mock_ask_string.assert_called_once_with("APIキー入力", "APIキーを入力してください:", show='*', parent=mock_tk_root) # _prompt_for_api_key が呼び出す
    mock_encrypt_api_key.assert_called_once_with("new_api_key_after_failure")
    mock_save_secure_settings.assert_called_once_with({"api_key": "encrypted_new_api_key_after_failure"})
    mock_show_info.assert_called_once_with("APIキー保存", "APIキーが安全に保存されました。", parent=mock_tk_root)
    assert result == "new_api_key_after_failure"
    mock_logger_config.assert_has_calls([
        call('info', "暗号化されたAPIキーをファイルから読み込み、復号化を試みます。"),
        call('error', "APIキーの復号化失敗。ユーザーにエラーを通知しました。"),
        call('info', "新しいAPIキーが入力され、保存されました。")
    ])

def test_check_and_prompt_api_key_decryption_failure_then_user_cancels(
    mock_show_info, mock_show_warning, mock_showerror, mock_ask_string,
    mock_decrypt_api_key, mock_encrypt_api_key, mock_load_secure_settings, mock_save_secure_settings, mock_logger_config, mock_tk_root
):
    """
    ファイルからの復号化が失敗した後、ユーザーが再入力をキャンセルした場合にNoneが返されるかテスト。
    """
    mock_load_secure_settings.return_value = {"api_key": "encrypted_key_from_file"}
    mock_decrypt_api_key.return_value = None # 復号化失敗
    mock_ask_string.return_value = None # _prompt_for_api_key からの返り値 (ユーザーがキャンセル)

    result = appsettings.check_and_prompt_api_key(mock_tk_root)

    mock_load_secure_settings.assert_called_once()
    mock_decrypt_api_key.assert_called_once_with("encrypted_key_from_file")
    mock_showerror.assert_called_once_with(
        "APIキー復号化エラー", "APIキーの復号化に失敗しました。キーが破損しているか、暗号化キーが変更された可能性があります。", parent=mock_tk_root
    )
    mock_ask_string.assert_called_once_with("APIキー入力", "APIキーを入力してください:", show='*', parent=mock_tk_root) # _prompt_for_api_key が呼び出す
    mock_encrypt_api_key.assert_not_called()
    mock_save_secure_settings.assert_not_called()
    mock_show_warning.assert_called_once_with("APIキーなし", "APIキーが入力されていません。機能が制限される可能性があります。", parent=mock_tk_root)
    assert result is None
    mock_logger_config.assert_has_calls([
        call('info', "暗号化されたAPIキーをファイルから読み込み、復号化を試みます。"),
        call('error', "APIキーの復号化失敗。ユーザーにエラーを通知しました。"),
        call('warning', "APIキーの入力がキャンセルされました。") # _prompt_for_api_key からのログ
    ])

def test_prompt_for_api_key_success_return_value(
    mock_ask_string, mock_logger_config, mock_tk_root
):
    """
    _prompt_for_api_key がAPIキーを正しく取得して返すかテスト。
    """
    mock_ask_string.return_value = "test_api_key"

    result = appsettings._prompt_for_api_key(mock_tk_root)

    mock_ask_string.assert_called_once_with(
        "APIキー入力",
        "APIキーを入力してください:",
        show='*',
        parent=mock_tk_root
    )
    assert result == "test_api_key"
    mock_logger_config.assert_not_called() # _prompt_for_api_key の成功時はログなし

def test_prompt_for_api_key_cancel_return_value(
    mock_ask_string, mock_logger_config, mock_tk_root
):
    """
    _prompt_for_api_key でユーザーがキャンセルした場合にNoneが返されるかテスト。
    """
    mock_ask_string.return_value = None

    result = appsettings._prompt_for_api_key(mock_tk_root)

    mock_ask_string.assert_called_once_with(
        "APIキー入力",
        "APIキーを入力してください:",
        show='*',
        parent=mock_tk_root
    )
    assert result is None
    mock_logger_config.assert_called_once_with('warning', "APIキーの入力がキャンセルされました。")
