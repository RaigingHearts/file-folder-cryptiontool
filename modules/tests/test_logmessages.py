# pythonapplicationbase\modules\tests\test_logmessages.py

import os
import sys
from unittest.mock import MagicMock, call, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_logmessages.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールをインポート
from modules import logmessages


@pytest.fixture(autouse=True)
def mock_loggerconfig_module(mocker):
    """
    loggerconfigモジュールをモックし、sys.modulesの状態をテストごとにリセットするフィクスチャ。
    mocker を使用して、sys.modules の一時的な変更を安全に管理。
    """
    # 各テストの開始時にmodules.loggerconfigをsys.modulesから完全に削除
    # これにより、各テストがクリーンな状態から開始される
    if 'modules.loggerconfig' in sys.modules:
        del sys.modules['modules.loggerconfig']

    mock_log_message = mocker.MagicMock()
    mock_logger_config_module = mocker.MagicMock()
    mock_logger_config_module.log_message = mock_log_message

    # loggerconfigをsys.modulesにモックとして追加 (後からパッチで操作できるように)
    mocker.patch.dict(sys.modules, {'modules.loggerconfig': mock_logger_config_module})

    yield mock_log_message # log_message関数モックをテストに提供

    # テスト後にsys.modulesの状態を元に戻す処理はmockerが自動で行うため、popしたものを戻す必要はない
    # autouse=True のフィクスチャなので、次のテスト実行時に再度クリーンアップされる


def test_get_logmessages_log_handling_when_loggerconfig_loaded(mock_loggerconfig_module, mocker):
    """
    loggerconfigモジュールがロードされている場合に、そのlog_message関数を正しく取得できるかテスト。
    """
    # このテストではloggerconfigがsys.modulesに存在し、正常にインポートできる状態をシミュレート
    # fixtureにより 'modules.loggerconfig' は既に mocker.MagicMock でパッチされている
    # _get_logmessages_log_handling は `if 'modules.loggerconfig' in sys.modules:` に入る
    
    log_func = logmessages._get_logmessages_log_handling()

    # 返された関数がモックされたlog_message関数であることを確認
    assert log_func is mock_loggerconfig_module

    # 実際にログ関数を呼び出し、モックが呼び出されたことを確認
    log_func('info', 'Test message from loaded loggerconfig', exc_info=False)
    mock_loggerconfig_module.assert_called_once_with('info', 'Test message from loaded loggerconfig', exc_info=False)

def test_get_logmessages_log_handling_when_loggerconfig_not_loaded(capsys, mocker):
    """
    loggerconfigモジュールがロードされていない（sys.modulesに存在しない）場合に、
    fallbackのprint関数が返され、かつ警告メッセージが標準エラー出力に表示されるかテスト。
    """
    # このテストでは、`modules.loggerconfig` が `sys.modules` に存在しない状態にする
    # fixtureが autouse=True なので、テスト開始時に `sys.modules['modules.loggerconfig']` は削除されている
    # つまり、`logmessages.py` の `if 'modules.loggerconfig' in sys.modules:` は False になる
    
    # さらに、その後の `from modules.loggerconfig import log_message` が成功するようにモックを設定
    # （ただし、このテストのシナリオは `loggerconfig` がロードされていない状態で警告が出ることなので、
    #  実際には次の行で ImportEror は発生しないようにする。つまり、ImportError ではない他の理由でフォールバックする場合）
    # 今回の `logmessages.py` の改訂により、ImportError以外で警告が出るパターンはなくなったため、
    # このテストケースの意図を「ImportErrorによって警告が出ること」に合わせるのが適切です。

    # ---- ここからテストロジックの変更 ----
    # 目的：sys.modulesにloggerconfigがなく、かつimportも成功しない（=警告が出る）ケース
    # 新しい logmessages.py のロジックでは、これは ImportError が起きた場合に該当する

    # sys.modulesからmodules.loggerconfigを完全に削除
    if 'modules.loggerconfig' in sys.modules:
        del sys.modules['modules.loggerconfig']

    # loggerconfigのインポートが失敗し、警告が出るように __import__ をモック
    mocker.patch('builtins.__import__', side_effect=lambda name, *args, **kwargs: 
        _original_import_with_error(name, *args, **kwargs, error_module='modules.loggerconfig', should_raise_error=True))

    log_func = logmessages._get_logmessages_log_handling()

    # 返された関数がラムダ関数（fallback）であることを確認
    assert callable(log_func)
    assert not isinstance(log_func, MagicMock)

    # 実際にログ関数を呼び出し、標準エラー出力にメッセージが出力されることを確認
    log_func('warning', 'Fallback log message')
    captured = capsys.readouterr()
    assert "[WARNING] Fallback log message" in captured.err # logmessages.py の変更により、この形に
    assert "Warning: loggerconfig not yet loaded when logmessages tried to log (ImportError)." in captured.err


def test_get_logmessages_log_handling_with_exception_on_import(capsys, mocker):
    """
    loggerconfigのインポート中にImportErrorが発生した場合に、fallbackのprint関数が返されるかテスト。
    ただし、このテストでは、警告メッセージが出力されない（別のImportErrorパス）。

    NOTE: logmessages.pyの最新の修正により、このテストの意図は
          「sys.modulesにloggerconfigがない状態でimportに失敗した場合に警告が出ること」に変わります。
          そのため、前回のテスト名と意図が被ります。
          テストの重複を避けるため、このテストケースは削除するか、
          より具体的な「外部のImportErrorハンドリング」のテストに焦点を当てる必要があります。

          現在の `logmessages.py` のロジックでは、`_get_logmessages_log_handling()` の一番外側の `try...except ImportError` は、
          `modules.logmessages` 自体が `modules.loggerconfig` をインポートしようとした時に
          そのインポートがモジュールレベルで失敗した場合を想定しています。
          しかし、`logmessages.py` のトップレベルには `import loggerconfig` がないため、このパスは事実上到達しません。
          そのため、このテストケースは削除するのが適切です。
          
          現在の `logmessages.py` の修正意図とテストロジックの重複を考慮し、
          `test_get_logmessages_log_handling_with_exception_on_import` を削除することを提案します。
          `test_get_logmessages_log_handling_when_loggerconfig_not_loaded` が、
          `loggerconfig` が利用できない場合の警告とフォールバックをカバーします。
    """
    pytest.skip("Test case is redundant given the revised logmessages.py logic and test_get_logmessages_log_handling_when_loggerconfig_not_loaded covers the relevant scenario.")

# __import__を安全にモックするためのヘルパー関数
_original_import = __builtins__['__import__']

def _original_import_with_error(name, *args, error_module, should_raise_error=False, **kwargs):
    if name == error_module and should_raise_error:
        raise ImportError(f"Simulated import error for {error_module}")
    return _original_import(name, *args, **kwargs)
