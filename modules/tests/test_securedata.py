# pythonapplicationbase\modules\tests\test_securedata.py

import os
import shutil
import sys
from unittest.mock import MagicMock, call, mock_open, patch

import pytest
from cryptography.fernet import Fernet, InvalidToken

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
TEST_APPDATA_DIRNAME = "test_appdata_securedata" # appconfig.APPDATA_DIRNAMEのモック用

@pytest.fixture(autouse=True)
def setup_teardown_securedata():
    """テストごとにappconfigのパスとディレクトリをリセットするフィクスチャ"""
    original_appdata_dirpath = appconfig.APPDATA_DIRPATH
    original_encryption_key_file_path = appconfig.ENCRYPTIONKEY_FILEPATH
    original_appdata_dirname = getattr(appconfig, 'APPDATA_DIRNAME', None) # APPDATA_DIRNAMEが存在しない場合を考慮

    appconfig.APPDATA_DIRPATH = TEST_APPDATA_DIR
    appconfig.ENCRYPTIONKEY_FILEPATH = TEST_ENCRYPTION_KEY_FILE_PATH
    appconfig.APPDATA_DIRNAME = TEST_APPDATA_DIRNAME # APPDATA_DIRNAMEもモック

    # テスト用ディレクトリが存在しない場合は作成
    if not os.path.exists(TEST_APPDATA_DIR):
        os.makedirs(TEST_APPDATA_DIR)

    # 既存のキーファイルを削除
    if os.path.exists(TEST_ENCRYPTION_KEY_FILE_PATH):
        os.remove(TEST_ENCRYPTION_KEY_FILE_PATH)

    yield # テスト実行

    # テスト後に元の設定に戻す
    appconfig.APPDATA_DIRPATH = original_appdata_dirpath
    appconfig.ENCRYPTIONKEY_FILEPATH = original_encryption_key_file_path
    if original_appdata_dirname is not None:
        appconfig.APPDATA_DIRNAME = original_appdata_dirname
    else:
        # 元々存在しなかった場合は削除
        if hasattr(appconfig, 'APPDATA_DIRNAME'):
            del appconfig.APPDATA_DIRNAME

    # テスト用ディレクトリをクリーンアップ
    if os.path.exists(TEST_APPDATA_DIR):
        shutil.rmtree(TEST_APPDATA_DIR)

# logmessagesモジュールの_get_logmessages_log_handling関数をモック
@pytest.fixture(autouse=True)
def mock_logmessages_log_handling(mocker):
    """logmessages._get_logmessages_log_handling をモックするフィクスチャ"""
    mock_log_message = mocker.MagicMock()
    mocker.patch('modules.logmessages._get_logmessages_log_handling', return_value=mock_log_message)
    return mock_log_message

# --- テストケース ---

@patch('os.makedirs')
@patch('os.path.exists', return_value=False)
def test_check_appdata_path_creates_dir(mock_exists, mock_makedirs, mock_logmessages_log_handling):
    """アプリケーションデータディレクトリが存在しない場合に作成されるかテスト"""
    result = secure_data.check_appdata_path() # 戻り値も確認
    assert result is True
    mock_exists.assert_called_once_with(appconfig.APPDATA_DIRPATH)
    mock_makedirs.assert_called_once_with(appconfig.APPDATA_DIRPATH)
    mock_logmessages_log_handling.assert_called_once_with('info', f"{appconfig.APPDATA_DIRNAME} を作成しました。")

@patch('os.makedirs', side_effect=OSError("Permission denied"))
@patch('os.path.exists', return_value=False)
def test_check_appdata_path_creation_fails(mock_exists, mock_makedirs, mock_logmessages_log_handling):
    """アプリケーションデータディレクトリの作成が失敗した場合にエラーログが出力され、Falseを返すかテスト"""
    result = secure_data.check_appdata_path()
    assert result is False # Falseが返されることを確認
    mock_exists.assert_called_once_with(appconfig.APPDATA_DIRPATH)
    mock_makedirs.assert_called_once_with(appconfig.APPDATA_DIRPATH)
    mock_logmessages_log_handling.assert_called_once_with('error', f"アプリケーションデータディレクトリ '{appconfig.APPDATA_DIRNAME}' の作成中にエラーが発生しました: Permission denied", exc_info=True)

@patch('os.path.exists', return_value=True)
@patch('os.makedirs') # 存在する場合はmakedirsが呼ばれないことを確認するため
def test_check_appdata_path_exists(mock_makedirs, mock_exists, mock_logmessages_log_handling):
    """アプリケーションデータディレクトリが既に存在する場合に何も行われず、Trueを返すかテスト"""
    result = secure_data.check_appdata_path()
    assert result is True # Trueが返されることを確認
    mock_exists.assert_called_once_with(appconfig.APPDATA_DIRPATH)
    mock_makedirs.assert_not_called()
    mock_logmessages_log_handling.assert_not_called() # ログは出力されない

@patch('cryptography.fernet.Fernet.generate_key', return_value=b'generated_key_for_test_12345678901234567890') # 32バイトのURLセーフBase64エンコードキーをモック
@patch('builtins.open', new_callable=mock_open)
@patch('modules.securedata.check_appdata_path', return_value=True) # check_appdata_pathが成功するようにモック
def test_generate_key(mock_check_appdata_path, mock_file_open, mock_generate_key, mock_logmessages_log_handling):
    """generate_keyが新しいキーを生成し、ファイルに保存するかテスト"""
    key = secure_data.generate_key()
    expected_key = b'generated_key_for_test_12345678901234567890'
    assert key == expected_key
    mock_generate_key.assert_called_once()
    mock_check_appdata_path.assert_called_once()
    mock_file_open.assert_called_once_with(appconfig.ENCRYPTIONKEY_FILEPATH, 'wb')
    mock_file_open().write.assert_called_once_with(expected_key)
    mock_logmessages_log_handling.assert_has_calls([
        call('info', f"新しい暗号化キーが '{appconfig.ENCRYPTIONKEY_FILENAME}' に生成され、保存されました。"),
        call('warning', f"'{appconfig.ENCRYPTIONKEY_FILENAME}' は機密情報です。取り扱いには十分留意してください。")
    ])

@patch('os.path.exists', side_effect=[True, True]) # check_appdata_path用とos.path.exists(ENCRYPTIONKEY_FILEPATH)用
@patch('builtins.open', new_callable=mock_open, read_data=b'loaded_key_for_test_12345678901234567890') # 32バイトの有効なキー
@patch('modules.securedata.check_appdata_path', return_value=True) # check_appdata_pathが成功するようにモック
def test_load_key_exists(mock_check_appdata_path, mock_open, mock_exists, mock_logmessages_log_handling):
    """キーファイルが存在する場合にキーをロードするかテスト"""
    key = secure_data.load_key()
    expected_key = b'loaded_key_for_test_12345678901234567890'
    assert key == expected_key
    mock_check_appdata_path.assert_called_once()
    # os.path.existsの呼び出しが適切か確認
    # load_key内で`os.path.exists(appconfig.ENCRYPTIONKEY_FILEPATH)`が呼ばれる
    mock_exists.assert_called_once_with(appconfig.ENCRYPTIONKEY_FILEPATH)
    mock_open.assert_called_once_with(appconfig.ENCRYPTIONKEY_FILEPATH, 'rb')
    mock_logmessages_log_handling.assert_called_once_with('info', f"暗号化キーが '{appconfig.ENCRYPTIONKEY_FILENAME}' から読み込まれました。")

@patch('os.path.exists', side_effect=[True, False]) # check_appdata_path用とos.path.exists(ENCRYPTIONKEY_FILEPATH)用
@patch('modules.securedata.generate_key', return_value=b'new_generated_key_for_test_12345678901234') # 32バイトの有効なキー
@patch('modules.securedata.check_appdata_path', return_value=True) # check_appdata_pathが成功するようにモック
def test_load_key_not_exists(mock_check_appdata_path, mock_generate_key, mock_exists, mock_logmessages_log_handling):
    """キーファイルが存在しない場合に新しいキーを生成し、ロードするかテスト"""
    key = secure_data.load_key()
    expected_key = b'new_generated_key_for_test_12345678901234'
    assert key == expected_key
    mock_check_appdata_path.assert_called_once()
    mock_exists.assert_called_once_with(appconfig.ENCRYPTIONKEY_FILEPATH)
    mock_generate_key.assert_called_once()

# get_fernetのテストでは、Fernetキーが32バイトのBase64エンコードされたバイトであることを保証する必要がある
@patch('modules.securedata.load_key', return_value=Fernet.generate_key()) # 実際に有効なキーを生成して返す
def test_get_fernet(mock_load_key):
    """get_fernetがFernetオブジェクトを返すかテスト"""
    fernet_obj = secure_data.get_fernet()
    assert isinstance(fernet_obj, Fernet)
    mock_load_key.assert_called_once()

@patch.object(Fernet, 'encrypt', return_value=b'encrypted_bytes')
@patch('modules.securedata.get_fernet')
def test_encrypt_api_key_success(mock_get_fernet, mock_encrypt, mock_logmessages_log_handling):
    """APIキーの暗号化が成功するかテスト"""
    # Fernetオブジェクトのモックを設定
    mock_fernet_instance = MagicMock()
    mock_get_fernet.return_value = mock_fernet_instance
    mock_fernet_instance.encrypt.return_value = b'encrypted_bytes'

    original_api_key = "my_secret_api_key"
    encrypted_key = secure_data.encrypt_api_key(original_api_key)
    assert encrypted_key == b'encrypted_bytes'.decode('utf-8')
    mock_get_fernet.assert_called_once()
    mock_fernet_instance.encrypt.assert_called_once_with(original_api_key.encode('utf-8'))
    mock_logmessages_log_handling.assert_called_once_with('info', "APIキーが暗号化されました。")

@patch.object(Fernet, 'encrypt', side_effect=Exception("Encryption error"))
@patch('modules.securedata.get_fernet')
def test_encrypt_api_key_failure(mock_get_fernet, mock_encrypt, mock_logmessages_log_handling):
    """APIキーの暗号化が失敗した場合に空文字列を返すかテスト"""
    mock_fernet_instance = MagicMock()
    mock_get_fernet.return_value = mock_fernet_instance
    mock_fernet_instance.encrypt.side_effect = Exception("Encryption error")

    original_api_key = "my_secret_api_key"
    encrypted_key = secure_data.encrypt_api_key(original_api_key)
    assert encrypted_key == ""
    mock_get_fernet.assert_called_once()
    mock_fernet_instance.encrypt.assert_called_once_with(original_api_key.encode('utf-8'))
    mock_logmessages_log_handling.assert_called_once_with('error', "APIキーの暗号化に失敗しました: Encryption error", exc_info=True)


@patch.object(Fernet, 'decrypt', return_value=b'decrypted_bytes')
@patch('modules.securedata.get_fernet')
def test_decrypt_api_key_success(mock_get_fernet, mock_decrypt, mock_logmessages_log_handling):
    """暗号化されたAPIキーの復号化が成功するかテスト"""
    mock_fernet_instance = MagicMock()
    mock_get_fernet.return_value = mock_fernet_instance
    mock_fernet_instance.decrypt.return_value = b'decrypted_bytes'

    encrypted_key = "encrypted_api_key"
    decrypted_key = secure_data.decrypt_api_key(encrypted_key)
    assert decrypted_key == b'decrypted_bytes'.decode('utf-8')
    mock_get_fernet.assert_called_once()
    mock_fernet_instance.decrypt.assert_called_once_with(encrypted_key.encode('utf-8'))
    mock_logmessages_log_handling.assert_called_once_with('info', "APIキーが復号化されました。")

@patch.object(Fernet, 'decrypt', side_effect=InvalidToken("Invalid token"))
@patch('modules.securedata.get_fernet')
def test_decrypt_api_key_invalid_token(mock_get_fernet, mock_decrypt, mock_logmessages_log_handling):
    """InvalidTokenエラー発生時にNoneを返し、適切なログを記録するかテスト"""
    mock_fernet_instance = MagicMock()
    mock_get_fernet.return_value = mock_fernet_instance
    mock_fernet_instance.decrypt.side_effect = InvalidToken("Invalid token")

    encrypted_key = "invalid_encrypted_key"
    decrypted_key = secure_data.decrypt_api_key(encrypted_key)
    assert decrypted_key is None
    mock_get_fernet.assert_called_once()
    mock_fernet_instance.decrypt.assert_called_once_with(encrypted_key.encode('utf-8'))
    # ログメッセージの期待値をdatahandler.pyの変更に合わせて修正
    mock_logmessages_log_handling.assert_called_once_with('error', "APIキーの復号化に失敗しました: 無効なトークンです。Invalid token", exc_info=True)

@patch.object(Fernet, 'decrypt', side_effect=Exception("Decryption error"))
@patch('modules.securedata.get_fernet')
def test_decrypt_api_key_general_failure(mock_get_fernet, mock_decrypt, mock_logmessages_log_handling):
    """その他の復号化エラー発生時にNoneを返すかテスト"""
    mock_fernet_instance = MagicMock()
    mock_get_fernet.return_value = mock_fernet_instance
    mock_fernet_instance.decrypt.side_effect = Exception("Decryption error")

    encrypted_key = "some_encrypted_key"
    decrypted_key = secure_data.decrypt_api_key(encrypted_key)
    assert decrypted_key is None
    mock_get_fernet.assert_called_once()
    mock_fernet_instance.decrypt.assert_called_once_with(encrypted_key.encode('utf-8'))
    mock_logmessages_log_handling.assert_called_once_with('error', "APIキーの復号化に失敗しました: Decryption error", exc_info=True)
    