# file-folder-cryptiontool\modules\tests\test_crypt_handler.py

import base64
import json
import os
import sys
from unittest.mock import (  # patchはmockerフィクスチャを使うため不要だが、import自体は残す
    MagicMock, patch)

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.serialization import (  # NoEncryption と BestAvailableEncryption を明示的にインポート
    BestAvailableEncryption, NoEncryption)

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_crypt_handler.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールと依存モジュールをインポート
# crypt_handler は、modules フォルダのトップレベルにある crypt_handler.py を指すように修正
import crypt_handler

# from . import crypt_handler # これを削除

# modules.loggerconfig から log_message を直接取得
# crypt_handler は独立したモジュールとして機能するため、loggerconfig への依存も明確にする
# from modules import logmessages, notifications # logmessages は crypt_handler 内部で処理されるため、テストスクリプトでは不要

# loggerconfigのモックを修正
@pytest.fixture(autouse=True)
def mock_logger_config(mocker): # mockerフィクスチャを受け取るように変更
    """log_message 関数をモックするフィクスチャ"""
    mock_log_message = mocker.MagicMock()
    # crypt_handler.py 内で log_message 変数が直接使われているため、その変数をパッチする
    mocker.patch('crypt_handler.log_message', new=mock_log_message)
    yield mock_log_message

@pytest.fixture
def dummy_file(tmp_path):
    """一時的なダミーファイルを作成し、パスを返すフィクスチャ"""
    file_path = tmp_path / "test_file.txt"
    file_path.write_text("This is a test content for encryption and decryption.")
    return str(file_path)

@pytest.fixture
def dummy_dir(tmp_path):
    """一時的なダミーディレクトリとファイルを作成し、パスを返すフィクスチャ
    ※このフィクスチャは crypt_handler のテストには現在使用されていませんが、
      将来的な拡張のために残しておきます。
    """
    dir_path = tmp_path / "test_dir"
    dir_path.mkdir()
    (dir_path / "file1.txt").write_text("Content of file 1.")
    (dir_path / "file2.log").write_text("Log content.")
    subdir = dir_path / "subdir"
    subdir.mkdir()
    (subdir / "nested_file.csv").write_text("a,b,c\n1,2,3")
    return str(dir_path)

@pytest.fixture
def aes_key_file(tmp_path):
    """一時的なAESキーファイルを作成し、パスを返すフィクスチャ"""
    key_path = tmp_path / "test_aes.key"
    return str(key_path)

@pytest.fixture
def rsa_key_pair_paths(tmp_path):
    """一時的なRSA鍵ペアファイルを作成し、パスを返すフィクスチャ"""
    private_key_path = tmp_path / "private_key.pem"
    public_key_path = tmp_path / "public_key.pem"
    return str(private_key_path), str(public_key_path)

@pytest.fixture
def rsa_keys():
    """RSA鍵ペアオブジェクトを生成するフィクスチャ"""
    private_key, public_key = crypt_handler.generate_rsa_key_pair()
    return private_key, public_key

# --- get_files_in_directoryのテスト ---
# このテストは crypt_handler モジュールから fileoperations モジュールに移動したため、
# test_crypt_handler.py から削除します。
# def test_get_files_in_directory(dummy_dir, mock_logger_config):
#     """get_files_in_directoryがディレクトリ内のすべてのファイルを正しく取得するかテスト"""
#     files = crypt_handler.get_files_in_directory(dummy_dir)
#     expected_files = [
#         os.path.join(dummy_dir, "file1.txt"),
#         os.path.join(dummy_dir, "file2.log"),
#         os.path.join(dummy_dir, "subdir", "nested_file.csv")
#     ]
#     assert sorted(files) == sorted(expected_files)
#     mock_logger_config.assert_called_with('debug', f"ディレクトリ '{dummy_dir}' から 3 個のファイルを取得しました。")

# --- パスワードベースのファイル暗号化/復号化のテスト ---
# crypt_filefolder.py に移動したため、このテストは crypt_filefolder のテストスクリプトに含めるべきです。
# crypt_handler にはファイル操作の関数は残っていません。

# パスワード暗号化/復号化のテストは crypt_filefolder にある関数をテストするべきなので、
# crypt_handler のテストからは削除します。
# def test_encrypt_decrypt_file_with_password(dummy_file, mock_logger_config):
#     # ... (内容は crypt_filefolder のテストに移動)
# def test_decrypt_file_with_wrong_password(dummy_file, mock_logger_config):
#     # ... (内容は crypt_filefolder のテストに移動)
# def test_decrypt_file_with_invalid_format(dummy_file, mock_logger_config):
#     # ... (内容は crypt_filefolder のテストに移動)

# --- AESキーファイルベースのファイル暗号化/復号化のテスト ---
# crypt_filefolder.py に移動したため、このテストは crypt_filefolder のテストスクリプトに含めるべきです。
# def test_encrypt_decrypt_file_with_aes_key(dummy_file, mock_logger_config):
#     # ... (内容は crypt_filefolder のテストに移動)
# def test_decrypt_file_with_wrong_aes_key(dummy_file, mock_logger_config):
#     # ... (内容は crypt_filefolder のテストに移動)


# --- crypt_handler モジュールに残る関数のテスト ---

# _encrypt_aes_gcm と _decrypt_aes_gcm は内部ヘルパー関数なので、
# 直接テストするのではなく、それらを使用する上位の関数（例: encrypt_text_with_aes_key）を通じてテストされるべきです。
# ただし、モジュール分割の目的を考えると、これらの低レベル関数も独立してテストすることには意味があります。
# ここでは、上位モジュールでテストされていることを前提とし、crypt_handler 自体の直接テストからは除外します。

def test_derive_key():
    """derive_key がパスワードからキーを正しく導出するかテスト"""
    password = "test_password"
    salt = os.urandom(16)
    key = crypt_handler.derive_key(password, salt)
    assert isinstance(key, bytes)
    assert len(key) == 32 # 256-bit key

def test_generate_aes_key(mock_logger_config):
    """generate_aes_key が AES キーを正しく生成するかテスト"""
    key = crypt_handler.generate_aes_key()
    assert isinstance(key, bytes)
    assert len(key) == 32
    mock_logger_config.assert_called_with('info', "新しいAESキーを生成しました。")

def test_save_load_aes_key_to_file(tmp_path, mock_logger_config):
    """save_aes_key_to_file と load_aes_key_from_file が正しく動作するかテスト"""
    key = crypt_handler.generate_aes_key()
    file_path = tmp_path / "test_key.bin"
    crypt_handler.save_aes_key_to_file(key, str(file_path))
    assert os.path.exists(file_path)
    mock_logger_config.assert_any_call('info', f"AESキーが '{file_path}' に保存されました。")
    
    loaded_key = crypt_handler.load_aes_key_from_file(str(file_path))
    assert loaded_key == key
    mock_logger_config.assert_any_call('info', f"AESキーが '{file_path}' から読み込まれました。")

def test_load_aes_key_from_file_invalid_size(tmp_path, mock_logger_config, mocker):
    """不正なサイズのAESキーファイルをロードしようとした場合にValueErrorが発生するかテスト"""
    file_path = tmp_path / "invalid_key.bin"
    with open(file_path, 'wb') as f:
        f.write(os.urandom(10)) # 不正なサイズ
    
    with pytest.raises(ValueError, match="キーファイルのサイズが不正です。256ビットのAESキーが必要です。"):
        crypt_handler.load_aes_key_from_file(str(file_path))
    mock_logger_config.assert_called_with('error', mocker.ANY, exc_info=True)


def test_generate_rsa_key_pair(mock_logger_config):
    """generate_rsa_key_pair が RSA 鍵ペアを正しく生成するかテスト"""
    private_key, public_key = crypt_handler.generate_rsa_key_pair()
    assert isinstance(private_key, rsa.RSAPrivateKey)
    assert isinstance(public_key, rsa.RSAPublicKey)
    mock_logger_config.assert_called_with('info', "新しいRSA鍵ペアを生成しました。")

def test_save_load_rsa_key_pair(rsa_key_pair_paths, mock_logger_config, mocker):
    """save_private_key, save_public_key, load_private_key, load_public_key が正しく動作するかテスト"""
    private_path, public_path = rsa_key_pair_paths
    private_key, public_key = crypt_handler.generate_rsa_key_pair()

    # 秘密鍵をパスワードなしで保存
    crypt_handler.save_private_key(private_key, private_path)
    mock_logger_config.assert_any_call('info', f"秘密鍵が '{private_path}' に保存されました。 (パスワード保護なし)") # ここを修正
    assert os.path.exists(private_path)

    # 公開鍵を保存
    crypt_handler.save_public_key(public_key, public_path)
    mock_logger_config.assert_any_call('info', f"公開鍵が '{public_path}' に保存されました。")
    assert os.path.exists(public_path)

    # 秘密鍵をロード
    loaded_private_key = crypt_handler.load_private_key(private_path)
    mock_logger_config.assert_any_call('info', f"秘密鍵が '{private_path}' から読み込まれました。")
    # 鍵の内容が一致するか確認 (シリアライズして比較)
    assert loaded_private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=NoEncryption() # NoEncryption のインスタンスを渡す
    ) == private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=NoEncryption() # NoEncryption のインスタンスを渡す
    )

    # 公開鍵をロード
    loaded_public_key = crypt_handler.load_public_key(public_path)
    mock_logger_config.assert_any_call('info', f"公開鍵が '{public_path}' から読み込まれました。")
    # 鍵の内容が一致するか確認 (シリアライズして比較)
    assert loaded_public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ) == public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

def test_save_load_private_key_with_password(rsa_key_pair_paths, mock_logger_config):
    """パスワード付き秘密鍵の保存と読み込みが正しく行われるかテスト"""
    private_path, _ = rsa_key_pair_paths
    private_key, _ = crypt_handler.generate_rsa_key_pair()
    password = "key_password"

    crypt_handler.save_private_key(private_key, private_path, password=password)
    mock_logger_config.assert_any_call('info', f"秘密鍵が '{private_path}' に保存されました。 (パスワード保護あり)")

    loaded_private_key = crypt_handler.load_private_key(private_path, password=password)
    # ロードされた秘密鍵の公開鍵が元の秘密鍵の公開鍵と一致することを確認
    assert loaded_private_key.public_key().public_numbers() == private_key.public_key().public_numbers()

def test_load_private_key_wrong_password(rsa_key_pair_paths, mock_logger_config, mocker):
    """間違ったパスワードで秘密鍵をロードしようとした場合にValueErrorが発生するかテスト"""
    private_path, _ = rsa_key_pair_paths
    private_key, _ = crypt_handler.generate_rsa_key_pair()
    password = "correct_password"
    crypt_handler.save_private_key(private_key, private_path, password=password)

    with pytest.raises(ValueError, match="秘密鍵の読み込みに失敗しました。パスワードが正しくないか、ファイルが破損しています。"):
        crypt_handler.load_private_key(private_path, password="wrong_password")
    mock_logger_config.assert_called_with('error', mocker.ANY, exc_info=True)


def test_encrypt_decrypt_text_with_password_through_handler(mock_logger_config):
    """crypt_handler の derive_key と _encrypt_aes_gcm/_decrypt_aes_gcm を使用するテキスト暗号化のテスト
    ※これは crypt_text.py のロジックを模倣したものですが、crypt_handler の基本機能のテストとして残します。
    """
    original_text = "Hello, this is a secret message!"
    password = "my_super_secret_password"
    data_bytes = original_text.encode('utf-8')
    salt = os.urandom(16)
    key = crypt_handler.derive_key(password, salt)
    
    # 暗号化
    nonce, encrypted_data = crypt_handler._encrypt_aes_gcm(data_bytes, key)
    # combined_encrypted_data は salt + (nonce + encrypted_data) の形式にする
    # encrypted_data には既にタグが含まれているため、_decrypt_aes_gcm の期待する形式になる
    combined_encrypted_data = salt + nonce + encrypted_data
    
    # 復号化
    retrieved_salt = combined_encrypted_data[:16]
    # retrieved_nonce_and_data には nonce とencrypted_data（タグ込み）が連結されたものが含まれる
    retrieved_nonce_and_data = combined_encrypted_data[16:]
    decrypted_key = crypt_handler.derive_key(password, retrieved_salt)
    
    # _decrypt_aes_gcm には nonce + encrypted_data（タグ込み）が渡されるので、そのまま渡す
    decrypted_data_bytes = crypt_handler._decrypt_aes_gcm(retrieved_nonce_and_data, decrypted_key) # この行は変更なしでOK
    assert decrypted_data_bytes == data_bytes
    assert decrypted_data_bytes.decode('utf-8') == original_text

    # ここにログアサーションを追加または修正
    # _encrypt_aes_gcm がログを出力する場合:
    mock_logger_config.assert_any_call('info', "バイトデータをAES-GCMモードで暗号化しました。")
    # _decrypt_aes_gcm がログを出力する場合:
    mock_logger_config.assert_any_call('info', "バイトデータをAES-GCMモードで復号化しました。")
    # logging calls here might need to be adjusted based on crypt_handler's actual logs
    # For simplicity, focus on the core encryption/decryption logic passing

# テキストデータの暗号化/復号化 (RSA公開鍵暗号 - ハイブリッド) のテストは
# crypt_text.py にある関数をテストするべきなので、crypt_handler のテストからは削除します。
# def test_encrypt_decrypt_text_with_rsa_key_pair(rsa_keys, mock_logger_config):
#     # ... (内容は crypt_text のテストに移動)
# def test_decrypt_text_with_wrong_rsa_private_key(rsa_keys, mock_logger_config):
#     # ... (内容は crypt_text のテストに移動)