# file-folder-cryptiontool\modules\logmessages.py

# モジュール識別子: logmessages.py # コピーペースト作業での識別用。除去しないこと

"""
loggerconfigモジュールの参照と_get_logger_config_log_message関数の動的な取得を
各モジュール内で行っていたものをこのモジュールへ集約したログメッセージハンドラーとする
各モジュールとloggerconfigとの間で循環参照を避ける事を目的にしていたが、
この実装手段でも問題はないものの、DRYに関する原則からは逸脱しているため、
このたびの新規モジュールへの分離措置となった

現段階では、各モジュールに組み込まれている_get_logger_config_log_message関数の分離を行う

_get_logger_config_log_message関数名を_get_logmessages_log_handlingに変更

各モジュール内の関数で参照を行っていたlog_message = _get_logger_config_log_message()を
log_message = logmessages._get_logmessages_log_handling()に変更し、

from modules import logmessages
とともに置き換える
"""
import sys


# ログ出力のためにloggerconfigをインポート（循環参照を避けるため、動的に取得）
def _get_logmessages_log_handling():
    """
    loggerconfigモジュールのlog_message関数を動的に取得する。
    これにより、各モジュールとloggerconfig間の循環参照を避ける。
    """
    if 'modules.loggerconfig' in sys.modules:
        # loggerconfigが既にロードされている場合
        try:
            from modules.loggerconfig import log_message
            return log_message
        except ImportError:
            # ロード済みのはずだが何らかの理由でimportに失敗した場合
            # このケースは非常に稀だが、念のためFallback
            print("Error: loggerconfig module found in sys.modules but 'log_message' could not be imported.", file=sys.stderr)
            return lambda level, message, exc_info=False: print(f"[{level.upper()}] {message}", file=sys.stderr)
    else:
        # loggerconfigがまだロードされていない場合、または完全に利用できない場合
        try:
            # まずインポートを試みる
            from modules.loggerconfig import log_message
            return log_message
        except ImportError:
            # インポートに失敗した場合（モジュールが見つからない、またはインポート中にエラー）
            print("Warning: loggerconfig not yet loaded when logmessages tried to log (ImportError).", file=sys.stderr)
            return lambda level, message, exc_info=False: print(f"[{level.upper()}] {message}", file=sys.stderr)
