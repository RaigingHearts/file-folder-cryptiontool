# pythonapplicationbase\modules\tests\test_datahandler.py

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
from modules import datahandler, logmessages  # logmessages を追加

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

@pytest.fixture(autouse=True)
def mock_logger_config(mocker):
    """logmessages._get_logmessages_log_handling をモックするフィクスチャ"""
    mock_log_message = mocker.MagicMock()
    mocker.patch('modules.logmessages._get_logmessages_log_handling', return_value=mock_log_message)
    return mock_log_message

# --- テストケース ---

def test_save_json_to_file_success(mock_logger_config):
    """JSONデータが正しくファイルに保存されるかテスト"""
    test_data = {"name": "Test", "value": 123, "list": [1, 2, 3]}
    filename = "test_data.json"
    expected_filepath = os.path.join(TEST_OUTPUT_DIR, filename)
    
    result = datahandler.save_json_to_file(test_data, filename, output_dir=TEST_OUTPUT_DIR)
    
    assert result is True
    assert os.path.exists(expected_filepath)
    
    with open(expected_filepath, 'r', encoding='utf-8') as f:
        loaded_data = json.load(f)
    assert loaded_data == test_data
    # ログメッセージのファイルパスを絶対パスに変更
    mock_logger_config.assert_called_with('info', f"JSONデータが '{expected_filepath}' に保存されました。")

def test_save_json_to_file_no_output_dir(mock_logger_config):
    """output_dirがNoneの場合、実行スクリプトのディレクトリに保存されるかテスト"""
    test_data = {"key": "value"}
    filename = "no_dir_data.json"
    
    # sys.executable と __file__ のパスをモックしてテスト環境を制御
    # ここでは、実際にファイルが書き込まれるパスを正確にシミュレートする必要がある
    # datahandler.py内のロジックに合わせて、current_dirがTEST_OUTPUT_DIRになるように設定
    original_sys_executable = sys.executable
    original_os_abspath = os.path.abspath
    
    try:
        # sys.executable をモックして、PyInstaller フリーズ時のパスをシミュレート
        # この場合、TEST_OUTPUT_DIR が実行可能ファイルのディレクトリとなる
        # または、__file__ をモックして、通常実行時のスクリプトのディレクトリをシミュレート
        # 今回はテストのtmp_pathに近いTEST_OUTPUT_DIRをシミュレート
        sys.executable = os.path.join(TEST_OUTPUT_DIR, 'dummy_exe')
        
        # os.path.abspath(__file__) のモック
        # datahandler.py 内の os.path.abspath(__file__) がテストファイルのパスではなく、
        # fileoperations.py のパスを返すようにモックする必要がある。
        # または、テストの都合上、TEST_OUTPUT_DIR を返すようにする。
        # 今回はテストの便宜上、TEST_OUTPUT_DIRを返すようにモックする
        with patch('os.path.abspath', return_value=os.path.join(TEST_OUTPUT_DIR, 'dummy_script.py')):
             result = datahandler.save_json_to_file(test_data, filename, output_dir=None)
    
        expected_filepath = os.path.join(TEST_OUTPUT_DIR, filename)

        assert result is True
        assert os.path.exists(expected_filepath)
        mock_logger_config.assert_called_with('info', f"JSONデータが '{expected_filepath}' に保存されました。")
    finally:
        sys.executable = original_sys_executable
        os.path.abspath = original_os_abspath # patchをwith文で囲む代わりに手動で元に戻す

@patch('os.makedirs')
@patch('os.path.exists', side_effect=[False, True]) # 1回目は存在しない、2回目以降は存在する
@patch('builtins.open', new_callable=mock_open)
def test_save_json_to_file_create_directory_success(mock_open_file, mock_path_exists, mock_makedirs, mock_logger_config):
    """ディレクトリが存在しない場合に作成され、ファイルが正しく保存されるかテスト"""
    test_data = {"key": "value"}
    filename = "new_dir_data.json"
    new_dir = os.path.join(TEST_OUTPUT_DIR, "new_sub_dir")
    expected_filepath = os.path.join(new_dir, filename)
    
    result = datahandler.save_json_to_file(test_data, filename, output_dir=new_dir)
    
    assert result is True
    mock_makedirs.assert_called_once_with(new_dir)
    mock_logger_config.assert_any_call('info', f"出力ディレクトリ '{new_dir}' を作成しました。")
    mock_open_file.assert_called_once_with(expected_filepath, 'w', encoding='utf-8')
    mock_logger_config.assert_any_call('info', f"JSONデータが '{expected_filepath}' に保存されました。")

@patch('os.makedirs', side_effect=OSError("Permission denied"))
@patch('os.path.exists', return_value=False) # ディレクトリが存在しないと偽装
def test_save_json_to_file_create_directory_failure(mock_path_exists, mock_makedirs, mock_logger_config):
    """ディレクトリ作成失敗時にFalseを返すかテスト"""
    test_data = {"key": "value"}
    filename = "fail.json"
    new_dir = os.path.join(TEST_OUTPUT_DIR, "fail_dir")
    
    result = datahandler.save_json_to_file(test_data, filename, output_dir=new_dir)
    
    assert result is False
    mock_makedirs.assert_called_once_with(new_dir)
    mock_logger_config.assert_called_once_with('error', f"ディレクトリ '{new_dir}' の作成中にエラーが発生しました: Permission denied", exc_info=True)

@patch('builtins.open', new_callable=mock_open)
def test_save_json_to_file_io_error(mock_file_open, mock_logger_config):
    """IOError発生時にFalseを返すかテスト"""
    mock_file_open.side_effect = IOError("Disk full")
    test_data = {"key": "value"}
    filename = "io_error.json"
    expected_filepath = os.path.join(TEST_OUTPUT_DIR, filename) # ログメッセージのアサート用にパスを生成
    
    result = datahandler.save_json_to_file(test_data, filename, output_dir=TEST_OUTPUT_DIR)
    
    assert result is False
    mock_logger_config.assert_called_with('error', f"JSONファイルの保存中にエラーが発生しました: Disk full", exc_info=True)

@patch('builtins.open', new_callable=mock_open)
@patch('json.dump', side_effect=TypeError("Object not serializable"))
def test_save_json_to_file_json_encode_error(mock_json_dump, mock_file_open, mock_logger_config):
    """JSONEncodeError発生時にFalseを返し、適切なログを記録するかテスト"""
    test_data = {"key": object()} # シリアライズできないオブジェクト
    filename = "json_error.json"
    
    result = datahandler.save_json_to_file(test_data, filename, output_dir=TEST_OUTPUT_DIR)
    
    assert result is False
    mock_json_dump.assert_called_once()
    # ログメッセージの期待値をdatahandler.pyの変更に合わせて修正
    mock_logger_config.assert_called_with('error', f"JSONデータの整形またはパス結合中にエラーが発生しました: Object not serializable", exc_info=True)


def test_save_json_to_file_invalid_filename_type(mock_logger_config):
    """ファイル名が不正な型の場合のテスト (TypeErrorが捕捉されることを確認)"""
    test_data = {"key": "value"}
    filename = 123 # 不正なファイル名
    
    result = datahandler.save_json_to_file(test_data, filename, output_dir=TEST_OUTPUT_DIR) # type:ignore
    
    assert result is False
    # TypeErrorが捕捉され、ログに記録されることを確認
    mock_logger_config.assert_called_with('error',
        "JSONデータの整形またはパス結合中にエラーが発生しました: join() argument must be str, bytes, or os.PathLike object, not 'int'",
        exc_info=True
    )