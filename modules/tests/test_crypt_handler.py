# file-folder-cryptiontool\modules\tests\test_crypt_handler.py

import base64
import json
import os
import sys
from unittest.mock import MagicMock, patch

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_crypt_handler.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールと依存モジュールをインポート
import appconfig
from . import crypt_handler


# loggerconfigのモック
@pytest.fixture(autouse=True)
def mock_logger_config():
    with patch('modules.crypt_handler.loggerconfig.log_message') as mock_log_message:
        yield mock_log_message

@pytest.fixture
def dummy_file(tmp_path):
    """一時的なダミーファイルを作成し、パスを返すフィクスチャ"""
    file_path = tmp_path / "test_file.txt"
    file_path.write_text("This is a test content for encryption and decryption.")
    return str(file_path)

@pytest.fixture
def dummy_dir(tmp_path):
    """一時的なダミーディレクトリとファイルを作成し、パスを返すフィクスチャ"""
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
def test_get_files_in_directory(dummy_dir, mock_logger_config):
    """get_files_in_directoryがディレクトリ内のすべてのファイルを正しく取得するかテスト"""
    files = crypt_handler.get_files_in_directory(dummy_dir)
    expected_files = [
        os.path.join(dummy_dir, "file1.txt"),
        os.path.join(dummy_dir, "file2.log"),
        os.path.join(dummy_dir, "subdir", "nested_file.csv")
    ]
    assert sorted(files) == sorted(expected_files)
    mock_logger_config.assert_called_with('debug', f"ディレクトリ '{dummy_dir}' から 3 個のファイルを取得しました。")

# --- パスワードベースのファイル暗号化/復号化のテスト ---
def test_encrypt_decrypt_file_with_password(dummy_file, mock_logger_config):
    """パスワードでファイルを暗号化し、復号化できるかテスト"""
    original_content = "This is a test content for encryption and decryption."
    with open(dummy_file, 'w', encoding='utf-8') as f:
        f.write(original_content)
    
    password = "test_password"
    
    # 暗号化
    crypt_handler.encrypt_file_with_password(dummy_file, password)
    mock_logger_config.assert_any_call('info', f"ファイル '{dummy_file}' のパスワード暗号化を開始します。")
    mock_logger_config.assert_any_call('info', f"ファイル '{dummy_file}' がパスワードで暗号化されました。")

    # 暗号化されたファイルの内容が元の内容と異なることを確認
    with open(dummy_file, 'rb') as f:
        encrypted_data = f.read()
    assert encrypted_data != original_content.encode('utf-8')
    assert len(encrypted_data) > len(original_content.encode('utf-8')) + 16 + 12 # salt + nonce

    # 復号化
    crypt_handler.decrypt_file_with_password(dummy_file, password)
    mock_logger_config.assert_any_call('info', f"ファイル '{dummy_file}' のパスワード復号化を開始します。")
    mock_logger_config.assert_any_call('info', f"ファイル '{dummy_file}' がパスワードで復号化されました。")

    # 復号化されたファイルの内容が元の内容に戻っていることを確認
    with open(dummy_file, 'r', encoding='utf-8') as f:
        decrypted_content = f.read()
    assert decrypted_content == original_content

def test_decrypt_file_with_wrong_password(dummy_file, mock_logger_config):
    """間違ったパスワードで復号化しようとした場合にValueErrorが発生するかテスト"""
    original_content = "Some data."
    with open(dummy_file, 'w', encoding='utf-8') as f:
        f.write(original_content)
    
    password = "correct_password"
    crypt_handler.encrypt_file_with_password(dummy_file, password)

    wrong_password = "wrong_password"
    with pytest.raises(ValueError) as excinfo:
        crypt_handler.decrypt_file_with_password(dummy_file, wrong_password)
    assert "パスワードが正しくないか、データが破損しています。" in str(excinfo.value)
    mock_logger_config.assert_called_with('error', pytest.anything(), exc_info=True) # エラーログが出たことを確認

def test_decrypt_file_with_invalid_format(dummy_file, mock_logger_config):
    """不正な形式のファイルで復号化しようとした場合にValueErrorが発生するかテスト"""
    with open(dummy_file, 'w', encoding='utf-8') as f:
        f.write("short_invalid_data") # 短すぎるデータ
    
    password = "any_password"
    with pytest.raises(ValueError) as excinfo:
        crypt_handler.decrypt_file_with_password(dummy_file, password)
    assert "ファイルサイズが小さすぎます。不正な暗号化ファイルかもしれません。" in str(excinfo.value)
    mock_logger_config.assert_called_with('error', pytest.anything(), exc_info=True)

# --- AESキーファイルベースのファイル暗号化/復号化のテスト ---
def test_generate_save_load_aes_key(aes_key_file, mock_logger_config):
    """AESキーの生成、保存、読み込みが正しく行われるかテスト"""
    key = crypt_handler.generate_aes_key()
    assert isinstance(key, bytes)
    assert len(key) == 32 # 256-bit key

    crypt_handler.save_aes_key_to_file(key, aes_key_file)
    mock_logger_config.assert_any_call('info', f"AESキーが '{aes_key_file}' に保存されました。")
    assert os.path.exists(aes_key_file)

    loaded_key = crypt_handler.load_aes_key_from_file(aes_key_file)
    mock_logger_config.assert_any_call('info', f"AESキーが '{aes_key_file}' から読み込まれました。")
    assert loaded_key == key

def test_load_aes_key_from_file_invalid_size(aes_key_file, mock_logger_config):
    """不正なサイズのAESキーファイルを読み込もうとした場合にValueErrorが発生するかテスト"""
    with open(aes_key_file, 'wb') as f:
        f.write(b"short_key") # 意図的に短いキーを書き込む
    
    with pytest.raises(ValueError) as excinfo:
        crypt_handler.load_aes_key_from_file(aes_key_file)
    assert "キーファイルのサイズが不正です。256ビットのAESキーが必要です。" in str(excinfo.value)
    mock_logger_config.assert_called_with('error', pytest.anything(), exc_info=True)

def test_encrypt_decrypt_file_with_aes_key(dummy_file, mock_logger_config):
    """AESキーでファイルを暗号化し、復号化できるかテスト"""
    original_content = "Another test content for AES encryption."
    with open(dummy_file, 'w', encoding='utf-8') as f:
        f.write(original_content)
    
    aes_key = crypt_handler.generate_aes_key()

    # 暗号化
    crypt_handler.encrypt_file_with_aes_key(dummy_file, aes_key)
    mock_logger_config.assert_any_call('info', f"ファイル '{dummy_file}' のAESキー暗号化を開始します。")
    mock_logger_config.assert_any_call('info', f"ファイル '{dummy_file}' がAESキーで暗号化されました。")

    with open(dummy_file, 'rb') as f:
        encrypted_data = f.read()
    assert encrypted_data != original_content.encode('utf-8')
    assert len(encrypted_data) > len(original_content.encode('utf-8')) + 12 # nonce

    # 復号化
    crypt_handler.decrypt_file_with_aes_key(dummy_file, aes_key)
    mock_logger_config.assert_any_call('info', f"ファイル '{dummy_file}' のAESキー復号化を開始します。")
    mock_logger_config.assert_any_call('info', f"ファイル '{dummy_file}' がAESキーで復号化されました。")

    with open(dummy_file, 'r', encoding='utf-8') as f:
        decrypted_content = f.read()
    assert decrypted_content == original_content

def test_decrypt_file_with_wrong_aes_key(dummy_file, mock_logger_config):
    """間違ったAESキーで復号化しようとした場合にValueErrorが発生するかテスト"""
    original_content = "AES test data."
    with open(dummy_file, 'w', encoding='utf-8') as f:
        f.write(original_content)
    
    correct_aes_key = crypt_handler.generate_aes_key()
    crypt_handler.encrypt_file_with_aes_key(dummy_file, correct_aes_key)

    wrong_aes_key = os.urandom(32) # 別のランダムなキー
    with pytest.raises(ValueError) as excinfo:
        crypt_handler.decrypt_file_with_aes_key(dummy_file, wrong_aes_key)
    assert "AESキーが正しくないか、データが破損しています。" in str(excinfo.value)
    mock_logger_config.assert_called_with('error', pytest.anything(), exc_info=True)

# --- RSA鍵ペアの生成と保存/読み込みのテスト ---
def test_generate_save_load_rsa_key_pair(rsa_key_pair_paths, mock_logger_config):
    """RSA鍵ペアの生成、保存、読み込みが正しく行われるかテスト"""
    private_path, public_path = rsa_key_pair_paths
    private_key, public_key = crypt_handler.generate_rsa_key_pair()
    assert isinstance(private_key, rsa.RSAPrivateKey)
    assert isinstance(public_key, rsa.RSAPublicKey)
    mock_logger_config.assert_any_call('info', "新しいRSA鍵ペアを生成しました。")

    # 秘密鍵をパスワードなしで保存
    crypt_handler.save_private_key(private_key, private_path)
    mock_logger_config.assert_any_call('info', f"秘密鍵が '{private_path}' に保存されました。")
    assert os.path.exists(private_path)

    # 公開鍵を保存
    crypt_handler.save_public_key(public_key, public_path)
    mock_logger_config.assert_any_call('info', f"公開鍵が '{public_path}' に保存されました。")
    assert os.path.exists(public_path)

    # 秘密鍵をロード
    loaded_private_key = crypt_handler.load_private_key(private_path)
    mock_logger_config.assert_any_call('info', f"秘密鍵が '{private_path}' から読み込まれました。")
    assert loaded_private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption
    ) == private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption
    )

    # 公開鍵をロード
    loaded_public_key = crypt_handler.load_public_key(public_path)
    mock_logger_config.assert_any_call('info', f"公開鍵が '{public_path}' から読み込まれました。")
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
    assert loaded_private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(password.encode())
    ) == private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(password.encode())
    )

def test_load_private_key_wrong_password(rsa_key_pair_paths, mock_logger_config):
    """間違ったパスワードで秘密鍵をロードしようとした場合にValueErrorが発生するかテスト"""
    private_path, _ = rsa_key_pair_paths
    private_key, _ = crypt_handler.generate_rsa_key_pair()
    password = "correct_password"
    crypt_handler.save_private_key(private_key, private_path, password=password)

    with pytest.raises(ValueError) as excinfo:
        crypt_handler.load_private_key(private_path, password="wrong_password")
    assert "秘密鍵の読み込みに失敗しました。パスワードが正しくないか、ファイルが破損しています。" in str(excinfo.value)
    mock_logger_config.assert_called_with('error', pytest.anything(), exc_info=True)

# --- テキストデータの暗号化/復号化 (パスワード) ---
def test_encrypt_decrypt_text_with_password(mock_logger_config):
    """パスワードでテキストを暗号化し、復号化できるかテスト"""
    original_text = "Hello, this is a secret message!"
    password = "my_super_secret_password"

    encrypted_text = crypt_handler.encrypt_text_with_password(original_text, password)
    assert isinstance(encrypted_text, str)
    assert encrypted_text != original_text
    mock_logger_config.assert_any_call('info', "テキストのパスワード暗号化を開始します。")
    mock_logger_config.assert_any_call('info', "テキストがパスワードで暗号化されました。")

    decrypted_text = crypt_handler.decrypt_text_with_password(encrypted_text, password)
    assert decrypted_text == original_text
    mock_logger_config.assert_any_call('info', "テキストのパスワード復号化を開始します。")
    mock_logger_config.assert_any_call('info', "テキストがパスワードで復号化されました。")

def test_decrypt_text_with_wrong_password(mock_logger_config):
    """間違ったパスワードでテキストを復号化しようとした場合にValueErrorが発生するかテスト"""
    original_text = "Secret text."
    password = "correct_password"
    encrypted_text = crypt_handler.encrypt_text_with_password(original_text, password)

    with pytest.raises(ValueError) as excinfo:
        crypt_handler.decrypt_text_with_password(encrypted_text, "wrong_password")
    assert "テキストの復号化に失敗しました。パスワードが正しくないか、データが破損しています。" in str(excinfo.value)
    mock_logger_config.assert_called_with('error', pytest.anything(), exc_info=True)

# --- テキストデータの暗号化/復号化 (AESキー) ---
def test_encrypt_decrypt_text_with_aes_key(mock_logger_config):
    """AESキーでテキストを暗号化し、復号化できるかテスト"""
    original_text = "This is a text for AES key encryption."
    aes_key = crypt_handler.generate_aes_key()

    encrypted_text = crypt_handler.encrypt_text_with_aes_key(original_text, aes_key)
    assert isinstance(encrypted_text, str)
    assert encrypted_text != original_text
    mock_logger_config.assert_any_call('info', "テキストのAESキー暗号化を開始します。")
    mock_logger_config.assert_any_call('info', "テキストがAESキーで暗号化されました。")

    decrypted_text = crypt_handler.decrypt_text_with_aes_key(encrypted_text, aes_key)
    assert decrypted_text == original_text
    mock_logger_config.assert_any_call('info', "テキストのAESキー復号化を開始します。")
    mock_logger_config.assert_any_call('info', "テキストがAESキーで復号化されました。")

def test_decrypt_text_with_wrong_aes_key(mock_logger_config):
    """間違ったAESキーでテキストを復号化しようとした場合にValueErrorが発生するかテスト"""
    original_text = "AES key text."
    aes_key = crypt_handler.generate_aes_key()
    encrypted_text = crypt_handler.encrypt_text_with_aes_key(original_text, aes_key)

    wrong_aes_key = os.urandom(32) # 別のランダムなキー
    with pytest.raises(ValueError) as excinfo:
        crypt_handler.decrypt_text_with_aes_key(encrypted_text, wrong_aes_key)
    assert "テキストの復号化に失敗しました。AESキーが正しくないか、データが破損しています。" in str(excinfo.value)
    mock_logger_config.assert_called_with('error', pytest.anything(), exc_info=True)

# --- テキストデータの暗号化/復号化 (RSA公開鍵暗号 - ハイブリッド) ---
def test_encrypt_decrypt_text_with_rsa_key_pair(rsa_keys, mock_logger_config):
    """RSA鍵ペア（ハイブリッド方式）でテキストを暗号化し、復号化できるかテスト"""
    private_key, public_key = rsa_keys
    original_text = "This is a sensitive message for RSA encryption."

    encrypted_text_b64 = crypt_handler.encrypt_text_with_public_key(original_text, public_key)
    assert isinstance(encrypted_text_b64, str)
    assert encrypted_text_b64 != original_text
    mock_logger_config.assert_any_call('info', "テキストのRSA公開鍵暗号化を開始します (ハイブリッド方式)。")
    mock_logger_config.assert_any_call('info', "テキストがRSA公開鍵で暗号化されました (ハイブリッド方式)。")

    # 暗号化されたデータがJSON形式で構成されていることを確認
    decoded_b64 = base64.b64decode(encrypted_text_b64.encode('utf-8')).decode('utf-8')
    hybrid_data = json.loads(decoded_b64)
    assert "encrypted_aes_key" in hybrid_data
    assert "nonce" in hybrid_data
    assert "encrypted_data" in hybrid_data

    decrypted_text = crypt_handler.decrypt_text_with_private_key(encrypted_text_b64, private_key)
    assert decrypted_text == original_text
    mock_logger_config.assert_any_call('info', "テキストのRSA秘密鍵復号化を開始します (ハイブリッド方式)。")
    mock_logger_config.assert_any_call('info', "テキストがRSA秘密鍵で復号化されました (ハイブリッド方式)。")

def test_decrypt_text_with_wrong_rsa_private_key(rsa_keys, mock_logger_config):
    """間違った秘密鍵でテキストを復号化しようとした場合にValueErrorが発生するかテスト"""
    correct_private_key, public_key = rsa_keys
    wrong_private_key, _ = crypt_handler.generate_rsa_key_pair() # 別の秘密鍵

    original_text = "RSA hybrid test."
    encrypted_text_b64 = crypt_handler.encrypt_text_with_public_key(original_text, public_key)

    with pytest.raises(ValueError) as excinfo:
        crypt_handler.decrypt_text_with_private_key(encrypted_text_b64, wrong_private_key)
    assert "テキストの復号化に失敗しました。秘密鍵が正しくないか、データが破損しています。" in str(excinfo.value)
    mock_logger_config.assert_called_with('error', pytest.anything(), exc_info=True)

