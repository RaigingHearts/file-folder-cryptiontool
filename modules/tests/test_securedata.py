# file-folder-cryptiontool\modules\tests\test_securedata.py

import os
import shutil
import sys
from unittest.mock import MagicMock, mock_open, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_securedata.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールと依存モジュールをインポート
import appconfig
from modules import securedata as secure_data

# テスト用のAppdataディレクトリとキーファイルパスを設定
TEST_APPDATA_DIR = os.path.join(project_root_for_import, "test_appdata_securedata")
TEST_ENCRYPTION_KEY_FILE_PATH = os.path.join(TEST_APPDATA_DIR, "test_enc.key")

@pytest.fixture(autouse=True)
def setup_teardown_securedata():
    """テストごとにappconfigのパスとディレクトリをリセットするフィクスチャ"""
    original_appdata_dir = appconfig.APPDATA_DIR
    original_encryption_key_file_path = appconfig.ENCRYPTION_KEY_FILE_PATH
    appconfig.APPDATA_DIR = TEST_APPDATA_DIR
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
    appconfig.ENCRYPTION_KEY_FILE_PATH = original_encryption_key_file_path

# loggerconfigのモック
@pytest.fixture(autouse=True)
def mock_logger_config():
    with patch('modules.securedata._get_logger_config_log_message') as mock_get_log_message:
        mock_log_message = MagicMock()
        mock_get_log_message.return_value = mock_log_message
        yield mock_log_message

def test_check_appdata_path_creates_dir(mock_logger_config):
    """check_appdata_pathがディレクトリを作成するかテスト"""
    if os.path.exists(TEST_APPDATA_DIR):
        os.rmdir(TEST_APPDATA_DIR) # 確実に存在しない状態にする
    
    secure_data.check_appdata_path()
    assert os.path.exists(TEST_APPDATA_DIR)
    mock_logger_config.assert_called_with('info', f"{appconfig.APPDATA_FOLDER_NAME} を作成しました。")

def test_check_appdata_path_dir_exists(mock_logger_config):
    """check_appdata_pathがディレクトリが既に存在する場合にログを記録するかテスト"""
    # setup_teardown_securedataフィクスチャがディレクトリを作成済み
    secure_data.check_appdata_path()
    assert os.path.exists(TEST_APPDATA_DIR)
    mock_logger_config.assert_called_with('info', f"{appconfig.APPDATA_FOLDER_NAME} はすでに存在します。")

def test_generate_key_creates_and_saves_key(mock_logger_config):
    """generate_keyがキーを生成し、ファイルに保存するかテスト"""
    key = secure_data.generate_key()
    assert isinstance(key, bytes)
    assert len(key) > 0
    assert os.path.exists(TEST_ENCRYPTION_KEY_FILE_PATH)
    with open(TEST_ENCRYPTION_KEY_FILE_PATH, 'rb') as f:
        saved_key = f.read()
    assert saved_key == key
    mock_logger_config.assert_called_with('info', f"新しい暗号化キーが '{appconfig.ENCRYPTION_KEY_FILE_NAME}' に生成され、保存されました。")

@patch('builtins.open', new_callable=mock_open)
def test_generate_key_io_error(mock_file_open, mock_logger_config):
    """generate_keyがIOErrorを適切に処理するかテスト"""
    mock_file_open.side_effect = IOError("Disk full")
    key = secure_data.generate_key()
    assert isinstance(key, bytes) # キー自体は生成される
    mock_logger_config.assert_called_with('error', "暗号化キーの生成と保存中にエラーが発生しました: Disk full", exc_info=True)

def test_load_key_loads_existing_key(mock_logger_config):
    """load_keyが既存のキーをロードするかテスト"""
    # まずキーを生成して保存
    generated_key = secure_data.generate_key()
    mock_logger_config.reset_mock() # generate_keyのログをリセット

    loaded_key = secure_data.load_key()
    assert loaded_key == generated_key
    mock_logger_config.assert_called_with('info', f"暗号化キーが '{appconfig.ENCRYPTION_KEY_FILE_PATH}' から読み込まれました。")

def test_load_key_generates_new_if_not_found(mock_logger_config):
    """load_keyがファイルが見つからない場合に新しいキーを生成するかテスト"""
    if os.path.exists(TEST_ENCRYPTION_KEY_FILE_PATH):
        os.remove(TEST_ENCRYPTION_KEY_FILE_PATH) # 確実にファイルが存在しない状態にする
    
    loaded_key = secure_data.load_key()
    assert isinstance(loaded_key, bytes)
    assert os.path.exists(TEST_ENCRYPTION_KEY_FILE_PATH) # 新しいキーファイルが作成されたことを確認
    mock_logger_config.assert_any_call('info', f"暗号化キーファイル '{appconfig.ENCRYPTION_KEY_FILE_NAME}' が見つかりません。新しいキーを生成します。")
    mock_logger_config.assert_any_call('info', f"新しい暗号化キーが '{appconfig.ENCRYPTION_KEY_FILE_NAME}' に生成され、保存されました。")

@patch('builtins.open', new_callable=mock_open)
def test_load_key_io_error_generates_new(mock_file_open, mock_logger_config):
    """load_keyが読み込みIOError時に新しいキーを生成するかテスト"""
    mock_file_open.side_effect = [
        IOError("Corrupted file"), # load_keyでエラー
        mock_open().return_value # generate_keyで成功
    ]
    
    loaded_key = secure_data.load_key()
    assert isinstance(loaded_key, bytes)
    mock_logger_config.assert_any_call('error', "暗号化キーの読み込み中にエラーが発生しました: Corrupted file", exc_info=True)
    mock_logger_config.assert_any_call('info', f"新しい暗号化キーが '{appconfig.ENCRYPTION_KEY_FILE_NAME}' に生成され、保存されました。")

def test_encrypt_decrypt_api_key_success(mock_logger_config):
    """APIキーの暗号化と復号化が成功するかテスト"""
    original_api_key = "my_secret_api_key_123"
    encrypted_key = secure_data.encrypt_api_key(original_api_key)
    assert isinstance(encrypted_key, str)
    assert encrypted_key != original_api_key
    mock_logger_config.assert_any_call('info', "APIキーが暗号化されました。")
    
    decrypted_key = secure_data.decrypt_api_key(encrypted_key)
    assert decrypted_key == original_api_key
    mock_logger_config.assert_any_call('info', "APIキーが復号化されました。")

def test_encrypt_api_key_failure(mock_logger_config):
    """APIキーの暗号化が失敗した場合に空文字列を返すかテスト"""
    original_api_key = "my_secret_api_key_123"
    with patch.object(secure_data.Fernet, 'encrypt', side_effect=Exception("Encryption error")):
        encrypted_key = secure_data.encrypt_api_key(original_api_key)
        assert encrypted_key == ""
        mock_logger_config.assert_called_with('error', "APIキーの暗号化に失敗しました: Encryption error", exc_info=True)

def test_decrypt_api_key_failure(mock_logger_config):
    """APIキーの復号化が失敗した場合にNoneを返すかテスト"""
    encrypted_key = "invalid_encrypted_string"
    with patch.object(secure_data.Fernet, 'decrypt', side_effect=Exception("Decryption error")):
        decrypted_key = secure_data.decrypt_api_key(encrypted_key)
        assert decrypted_key is None
        mock_logger_config.assert_called_with('error', "APIキーの復号化に失敗しました: Decryption error", exc_info=True)

