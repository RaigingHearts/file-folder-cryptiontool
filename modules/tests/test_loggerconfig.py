# pythonapplicationbase\modules\tests\test_loggerconfig.py

import logging
import os
import sys
import tkinter as tk
from tkinter.scrolledtext import ScrolledText
from unittest.mock import ANY, MagicMock, call, mock_open, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_loggerconfig.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールと依存モジュールをインポート
import appconfig
from modules import loggerconfig

# テスト用のAppdataディレクトリとログファイルパスを設定
TEST_APPDATA_DIR = os.path.join(project_root_for_import, "test_appdata_loggerconfig")
TEST_LOG_FILE_PATH = os.path.join(TEST_APPDATA_DIR, "test_app.log")

@pytest.fixture(autouse=True)
def setup_teardown_logger():
    """
    テストごとにロガー設定をリセットし、テスト用のAppdataディレクトリを作成/削除するフィクスチャ。
    """
    original_appdata_dir = appconfig.APPDATA_DIRPATH
    original_log_file_path = appconfig.LOG_FILEPATH
    original_logger = loggerconfig._logger # 元のロガーインスタンスを保存
    # loggerconfig._initialized = False # _initialized フラグがあればリセット

    appconfig.APPDATA_DIRPATH = TEST_APPDATA_DIR
    appconfig.LOG_FILEPATH = TEST_LOG_FILE_PATH

    # テストディレクトリのクリーンアップ
    if os.path.exists(TEST_APPDATA_DIR):
        import shutil

        # ファイルがロックされている可能性があるため、エラーを無視して再試行
        try:
            shutil.rmtree(TEST_APPDATA_DIR)
        except OSError as e:
            print(f"Warning: Could not remove test directory {TEST_APPDATA_DIR}: {e}")

    os.makedirs(TEST_APPDATA_DIR, exist_ok=True)

    # ロガーのハンドラをクリアし、_loggerをNoneにリセット
    # これにより、各テストの前に _initialize_logger が確実に呼び出される
    if logging.getLogger(appconfig.APPNAME).hasHandlers():
        for handler in logging.getLogger(appconfig.APPNAME).handlers[:]:
            logging.getLogger(appconfig.APPNAME).removeHandler(handler)
    loggerconfig._logger = None
    # loggerconfig._initialized = False # _initialized フラグがあればリセット

    yield # テストの実行

    # テスト後のクリーンアップと元の設定の復元
    if os.path.exists(TEST_APPDATA_DIR):
        import shutil
        try:
            shutil.rmtree(TEST_APPDATA_DIR)
        except OSError as e:
            print(f"Warning: Could not remove test directory {TEST_APPDATA_DIR} during teardown: {e}")

    appconfig.APPDATA_DIRPATH = original_appdata_dir
    appconfig.LOG_FILEPATH = original_log_file_path
    
    # ロガーのハンドラをクリアし、元のロガーインスタンスに戻す（またはNoneにリセット）
    if logging.getLogger(appconfig.APPNAME).hasHandlers():
        for handler in logging.getLogger(appconfig.APPNAME).handlers[:]:
            logging.getLogger(appconfig.APPNAME).removeHandler(handler)
    loggerconfig._logger = original_logger # 元のロガーインスタンスに戻す

# _initialize_logger()のモック
@pytest.fixture
def mock_initialize_logger():
    with patch('modules.loggerconfig._initialize_logger') as mock:
        yield mock

# log_message が使用する内部のロガーインスタンスをモック
@pytest.fixture
def mock_internal_logger():
    # log_message が呼び出す実際のロガーオブジェクトをモック
    with patch('modules.loggerconfig._logger', new_callable=MagicMock) as mock_logger:
        yield mock_logger


# テストケース
# test_log_message_debug を含む他のすべての test_log_message_xxx 関数に、
# mock_internal_logger フィクスチャを追加します。

def test_log_message_debug(mock_internal_logger):
    """log_messageがDEBUGレベルで正しくログを記録するかテスト"""
    loggerconfig.log_message('debug', 'デバッグメッセージ')
    mock_internal_logger.debug.assert_called_once_with('デバッグメッセージ', exc_info=False)

def test_log_message_info(mock_internal_logger):
    """log_messageがINFOレベルで正しくログを記録するかテスト"""
    loggerconfig.log_message('info', '情報メッセージ')
    mock_internal_logger.info.assert_called_once_with('情報メッセージ', exc_info=False)

def test_log_message_warning(mock_internal_logger):
    """log_messageがWARNINGレベルで正しくログを記録するかテスト"""
    loggerconfig.log_message('warning', '警告メッセージ')
    mock_internal_logger.warning.assert_called_once_with('警告メッセージ', exc_info=False)

def test_log_message_error(mock_internal_logger):
    """log_messageがERRORレベルで正しくログを記録するかテスト"""
    loggerconfig.log_message('error', 'エラーメッセージ', exc_info=True)
    mock_internal_logger.error.assert_called_once_with('エラーメッセージ', exc_info=True)

def test_log_message_critical(mock_internal_logger):
    """log_messageがCRITICALレベルで正しくログを記録するかテスト"""
    loggerconfig.log_message('critical', '重大なエラーメッセージ')
    mock_internal_logger.critical.assert_called_once_with('重大なエラーメッセージ', exc_info=False)

# ... (既存の他のテストも同様に mock_internal_logger を追加)

@patch('modules.loggerconfig.os.path.exists', return_value=False)
@patch('modules.loggerconfig.os.makedirs')
@patch('modules.loggerconfig.logging.getLogger')
def test_initialize_logger_creates_appdata_dir(mock_get_logger, mock_makedirs, mock_exists):
    """_initialize_loggerがappdataディレクトリを作成するかテスト"""
    # _loggerをNoneにリセットし、強制的に初期化処理が走るようにする
    loggerconfig._logger = None 
    mock_logger = MagicMock()
    mock_get_logger.return_value = mock_logger
    
    loggerconfig._initialize_logger()
    
    mock_exists.assert_called_with(appconfig.APPDATA_DIRPATH)
    mock_makedirs.assert_called_once_with(appconfig.APPDATA_DIRPATH)
    mock_get_logger.assert_called_once_with(appconfig.APPNAME)
    mock_logger.setLevel.assert_called_once_with(logging.INFO)
    assert mock_logger.addHandler.call_count == 2 # ファイルハンドラとコンソールハンドラ

@patch('modules.loggerconfig.os.path.exists', return_value=True) # ディレクトリは存在すると仮定
@patch('modules.loggerconfig.logging.getLogger')
def test_initialize_logger_configures_handlers(mock_get_logger, mock_exists):
    """_initialize_loggerがハンドラを正しく設定するかテスト"""
    # _loggerをNoneにリセットし、強制的に初期化処理が走るようにする
    loggerconfig._logger = None 
    mock_logger = MagicMock()
    mock_get_logger.return_value = mock_logger
    
    # 既存のハンドラがある場合をシミュレート
    mock_logger.handlers = [MagicMock(), MagicMock()] 

    loggerconfig._initialize_logger()
    
    mock_get_logger.assert_called_once_with(appconfig.APPNAME)
    mock_logger.setLevel.assert_called_once_with(logging.INFO)
    # 既存のハンドラがクリアされたことを確認
    assert mock_logger.removeHandler.call_count == 2 
    # 新しいハンドラが追加されたことを確認
    assert mock_logger.addHandler.call_count == 2 

def test_logger_level_setting():
    """ロガーのレベル設定がINFOになっているかテスト"""
    # ここでは実際のロガーインスタンスが使われることを期待
    logger = logging.getLogger(appconfig.APPNAME)
    # loggerconfig._initialize_logger() が既に呼び出されているはず
    assert logger.level == logging.INFO

def test_log_message_unknown_level(mock_internal_logger):
    """log_messageが未知のレベルをINFOとしてログに記録するかテスト"""
    loggerconfig.log_message('unknown', '未知のレベルメッセージ')
    mock_internal_logger.info.assert_called_once_with('未知のログレベル \'unknown\': 未知のレベルメッセージ', exc_info=False)

def test_show_log_window_exists(mocker, mock_tk_root): # mock_tk_root はそのまま使用
    """show_log_windowがログファイルを読み込み、表示するかテスト"""
    # Tkinterモジュールのインポートパスを正しく指定
    MockToplevel = mocker.patch('modules.loggerconfig.tk.Toplevel')
    MockScrolledText = mocker.patch('modules.loggerconfig.ScrolledText')
    mock_exists = mocker.patch('modules.loggerconfig.os.path.exists', return_value=True)
    mock_open_func = mocker.patch('modules.loggerconfig.open', mock_open(read_data="Test log content"), create=True)
    mock_log_message = mocker.patch('modules.loggerconfig.log_message')

    mock_toplevel_instance = MockToplevel.return_value
    mock_text_area_instance = MockScrolledText.return_value
    
    # tk.Buttonをモックし、コマンドが呼ばれることを確認
    MockButton = mocker.patch('modules.loggerconfig.tk.Button')
    mock_button_instance = MockButton.return_value
    
    # ここでshow_log_windowを呼び出す前に、
    # 依存する Tkinter オブジェクトがモックされていることを確認
    # loggerconfig.show_log_window(mock_tk_root) # もし show_log_window がルートウィンドウを引数に取るなら
    loggerconfig.show_log_window() # 現在のコードでは引数なし

    MockToplevel.assert_called_once()
    mock_toplevel_instance.title.assert_called_once_with("ログ表示")
    mock_toplevel_instance.geometry.assert_called_once_with("800x600")
    MockScrolledText.assert_called_once_with(mock_toplevel_instance, wrap=tk.WORD, width=100, height=30)
    mock_text_area_instance.pack.assert_called_once()
    mock_exists.assert_called_once_with(appconfig.LOG_FILEPATH)
    mock_open_func.assert_called_once_with(appconfig.LOG_FILEPATH, 'r', encoding='utf-8')
    mock_text_area_instance.insert.assert_called_once_with(tk.END, "Test log content")
    mock_text_area_instance.see.assert_called_once_with(tk.END)
    mock_log_message.assert_not_called() # 成功時はログメッセージは呼ばれない

    # refresh_button のコマンドが設定されていることを確認
    MockButton.assert_called_once_with(mock_toplevel_instance, text="最新のログを読み込む", command=ANY)
    mock_button_instance.pack.assert_called_once()
    
    mock_toplevel_instance.protocol.assert_called_once_with("WM_DELETE_WINDOW", mock_toplevel_instance.destroy)

# test_show_log_window_not_exists の修正
# `mocker` フィクスチャを使用するように変更
def test_show_log_window_not_exists(mocker, mock_tk_root):
    """show_log_windowがログファイルが存在しない場合に適切に処理するかテスト"""
    MockToplevel = mocker.patch('modules.loggerconfig.tk.Toplevel')
    MockScrolledText = mocker.patch('modules.loggerconfig.ScrolledText')
    mock_exists = mocker.patch('modules.loggerconfig.os.path.exists', return_value=False)
    mock_log_message = mocker.patch('modules.loggerconfig.log_message')
    
    MockButton = mocker.patch('modules.loggerconfig.tk.Button') # Buttonもモック

    mock_toplevel_instance = MockToplevel.return_value
    mock_text_area_instance = MockScrolledText.return_value
    
    loggerconfig.show_log_window()
    
    MockToplevel.assert_called_once()
    mock_exists.assert_called_once_with(appconfig.LOG_FILEPATH)
    mock_text_area_instance.insert.assert_called_once_with(tk.END, "ログファイルはまだ存在しません。")
    mock_log_message.assert_called_once_with('info', f"ログファイル '{appconfig.LOG_FILENAME}' が見つかりません。")

# test_show_log_window_io_error の修正
# `mocker` フィクスチャを使用するように変更
def test_show_log_window_io_error(mocker, mock_tk_root):
    """show_log_windowがIOErrorを適切に処理するかテスト"""
    MockToplevel = mocker.patch('modules.loggerconfig.tk.Toplevel')
    MockScrolledText = mocker.patch('modules.loggerconfig.ScrolledText')
    mock_exists = mocker.patch('modules.loggerconfig.os.path.exists', return_value=True)
    mock_open_func = mocker.patch('modules.loggerconfig.open', side_effect=IOError("Permission denied"), create=True)
    mock_log_message = mocker.patch('modules.loggerconfig.log_message')
    
    MockButton = mocker.patch('modules.loggerconfig.tk.Button') # Buttonもモック

    mock_toplevel_instance = MockToplevel.return_value
    mock_text_area_instance = MockScrolledText.return_value
    
    loggerconfig.show_log_window()
    
    MockToplevel.assert_called_once()
    mock_exists.assert_called_once_with(appconfig.LOG_FILEPATH)
    mock_open_func.assert_called_once_with(appconfig.LOG_FILEPATH, 'r', encoding='utf-8')
    mock_text_area_instance.insert.assert_called_once() # エラーメッセージが挿入されることを確認
    # エラーログがexc_info=Trueで呼ばれていることを確認
    mock_log_message.assert_called_once_with('error', f"ログファイル '{appconfig.LOG_FILENAME}' の読み込みエラー: Permission denied", exc_info=True)

# Tkinterのテストのためのフィクスチャ（以前のテストで追加されていました）
@pytest.fixture
def mock_tk_root():
    """テスト用のTkinterルートウィンドウを作成し、テスト後に破棄するフィクスチャ"""
    with patch('tkinter.Tk') as MockTk:
        mock_root_instance = MockTk.return_value
        mock_root_instance.withdraw = MagicMock() # withdrawメソッドもモック
        mock_root_instance.destroy = MagicMock() # destroyメソッドもモック
        yield mock_root_instance
        
# log_message が呼び出す内部のロガーインスタンスをモック
# test_loggerconfig.py に既に存在する場合は重複しないように注意してください。
# このフィクスチャは、log_message の内部で `_logger` が `logging.Logger` インスタンスとして機能するように、
# `loggerconfig._logger` をモックします。

# `ANY` を使用するためのインポート
from unittest.mock import ANY
