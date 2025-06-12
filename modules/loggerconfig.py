# file-folder-cryptiontool\modules\loggerconfig.py

# モジュール識別子: loggerconfig.py # コピーペースト作業での識別用。除去しないこと

"""
ロギングライブラリを利用したログ収集管理モジュール。
アプリケーションの実行状況を記録し、コンソール出力とファイル出力の両方に対応する。
Tkinterアプリケーション内でログ表示ウィンドウを開く機能も提供する。
汎用性：最高 / モジュールタイプ：ユーティリティモジュール

利用したいPythonスクリプトへインポートして利用可能:
"from modules import loggerconfig"

メソッド構成:
├── "指定されたレベルでメッセージをログに記録"
│   └── "def log_message(level, message, exc_info=False):"
├── "ログファイルの内容を別ウィンドウに表示"
│   └── "def show_log_window():"
コピペ編集用罫線 '━┃┏┓┛┗┣┳┫┻╋' '─│┌┐┘└├┬┤┴┼'
"""

from __future__ import annotations

import logging
import os
import sys
import tkinter as tk
from logging.handlers import RotatingFileHandler
from tkinter.scrolledtext import ScrolledText

# アプリケーションのルートパスをsys.pathに追加してappconfigをインポート可能にする
# このモジュールはmain.pyからインポートされることを想定しているため、
# main.py側でsys.pathの設定が行われていることを前提とする。
# ただし、単体テストや直接実行の場合に備えて、ここでもパス設定を行う。
if getattr(sys, 'frozen', False):
    # PyInstallerでフリーズされた場合、実行ファイルのパスを基準にする
    _current_dir = os.path.dirname(sys.executable)
else:
    # スクリプトとして実行される場合、現在のファイルの親の親ディレクトリを基準にする
    # modules/loggerconfig.py -> modules -> project_root
    _current_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))

if _current_dir not in sys.path:
    sys.path.insert(0, _current_dir)

# appconfigをインポート
import appconfig

"""
Tkinter GUIを利用する場合は以下をインポート
import tkinter as tk
from tkinter.scrolledtext import ScrolledText
"""
# ロガーインスタンスをNoneで初期化しておく
_logger: logging.Logger | None = None # ここで型ヒントを追加

def _initialize_logger() -> logging.Logger: # 返り値の型ヒントも追加:
    """
    ロガーを初期化し、ハンドラーを設定する。
    この関数は一度だけ呼び出されるべき。
    """
    # グローバルな _logger を使用
    global _logger
    # 初期化されていない可能性を考慮（ただし、通常はモジュールロード時に初期化される）
    if _logger is not None:
        return _logger # すでに初期化されている場合は既存のロガーを返す
    
    # ロガーの設定
    _logger = logging.getLogger(appconfig.APPNAME)
    _logger.setLevel(logging.INFO) # デフォルトのログレベルをINFOに確定

    # ロガーが重複してハンドラーを追加しないようにクリア
    if _logger.handlers:
        for handler in _logger.handlers[:]:
            _logger.removeHandler(handler)

    # ログファイルハンドラー
    # アプリケーションデータの格納ディレクトリが存在するか確認し、なければ作成
    if not os.path.exists(appconfig.APPDATA_DIRPATH):
        try:
            os.makedirs(appconfig.APPDATA_DIRPATH)
            # ロガー設定前なので直接print
            print(f"INFO - {appconfig.APPDATA_DIRNAME} を作成しました。")
        except OSError as e:
            print(f"ERROR - {appconfig.APPDATA_DIRNAME} の作成に失敗しました: {e}")
            # ディレクトリ作成失敗時はログ出力もできないため、ここで処理を中断するか、
            # フォールバックメカニズムを検討する必要があります。
            # 例外を再raiseするか、エラーフラグを立てるなど。
            # テスト環境では発生しないことを前提とします。

    # ファイルハンドラ
    # ログファイルのパスは、メインスクリプトと同じフォルダを基準とする
    _file_handler = RotatingFileHandler(
        appconfig.LOG_FILEPATH,
        maxBytes=1048576, # 1MB
        backupCount=5,
        encoding='utf-8'
    )

    # フォーマッタ
    _file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
    _logger.addHandler(_file_handler)

    # コンソールハンドラー (開発用)
    _console_handler = logging.StreamHandler(sys.stdout)
    _console_handler.setFormatter(logging.Formatter('%(levelname)s - %(message)s'))
    _logger.addHandler(_console_handler)

    return _logger

# モジュールがロードされたときにロガーを初期化 (テスト環境ではフィクスチャでリセットされる)
_initialize_logger()

def log_message(level: str, message: str, exc_info: bool = False):
    """
    指定されたレベルでメッセージをログに記録する。
    """
    # グローバルな _logger を使用
    global _logger
    # 初期化されていない可能性を考慮（ただし、通常はモジュールロード時に初期化される）
    if _logger is None:
        _initialize_logger() # ここで再度初期化を試みる（安全策）
    
    # ここで _logger が None ではないことをPylanceに伝える
    # assert _logger is not None # これを追加しても良いが、以下のif/elifでカバーできる

    # Python 3.10 以降であれば、match/case文を使うとより簡潔に書けますが、
    # 既存のif-elif構造でも、_loggerがNoneではないことをPylanceが推論できるようになります。
    # ただし、確実性を高めるなら、log_messageの最初にNoneチェックを入れるのが最も安全です。
    # レベル判定順はINFO > WARNING > ERROR > CRITICAL > DEBUG > UNKNOWN or As INFO です。
    if _logger is not None: # 明示的なチェックを追加
        _level_lower = level.lower()
        if _level_lower == 'info':
            _logger.info(message, exc_info=exc_info)
        elif _level_lower == 'warning':
            _logger.warning(message, exc_info=exc_info)
        elif _level_lower == 'error':
            _logger.error(message, exc_info=exc_info)
        elif _level_lower == 'critical':
            _logger.critical(message, exc_info=exc_info)
        elif _level_lower == 'debug': # DEBUGを他のレベルの後ろに配置
            _logger.debug(message, exc_info=exc_info)
        else:
            _logger.info(f"未知のログレベル '{level}': {message}", exc_info=exc_info)
    else:
        # 万が一 _logger が None のままであれば、printなどでフォールバック
        print(f"ERROR: Logger not initialized. Could not log message: [{level}] {message}")

def show_log_window():
    """
    ログファイルの内容を別ウィンドウに表示する。
    Tkinterアプリケーション特化の機能であり、GUIアプリケーションでのみ利用されることを想定。
    """
    # Tkinterウィンドウのライフサイクル管理のため、新しいToplevelウィンドウを作成する
    # 通常はメインアプリケーションのrootウィンドウを渡して使うべきだが、
    # ここでは単体で動かすことを想定して簡易的に実装。
    # テストでGUI要素をモックする際は、この部分も適切にモックする必要がある。
    log_window = tk.Toplevel()
    log_window.title("ログ表示")
    log_window.geometry("800x600")

    text_area = ScrolledText(log_window, wrap=tk.WORD, width=100, height=30)
    text_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

    def load_log_content():
        """ログファイルの内容を読み込み、テキストエリアに表示する。"""
        text_area.delete('1.0', tk.END) # 既存の内容をクリア
        if os.path.exists(appconfig.LOG_FILEPATH):
            try:
                with open(appconfig.LOG_FILEPATH, 'r', encoding='utf-8') as f:
                    content = f.read()
                    text_area.insert(tk.END, content)
                text_area.see(tk.END) # 最下部までスクロール
            except IOError as e:
                text_area.insert(tk.END, f"ログファイルの読み込み中にエラーが発生しました: {e}")
                log_message('error', f"ログファイル '{appconfig.LOG_FILENAME}' の読み込みエラー: {e}", exc_info=True) # exc_info=Trueを追加
        else:
            text_area.insert(tk.END, "ログファイルはまだ存在しません。")
            log_message('info', f"ログファイル '{appconfig.LOG_FILENAME}' が見つかりません。")

    load_log_content() # ウィンドウ表示時にログをロード

    # 定期的にログを更新する（オプション）
    # log_window.after(5000, load_log_content) # 5秒ごとに更新する場合

    # 手動でログを更新する
    # 「最新のログを読み込む」ボタン
    refresh_button = tk.Button(log_window, text="最新のログを読み込む", command=load_log_content)
    refresh_button.pack(pady=5)

    # ウィンドウが閉じられたときにTkinterのメインループに影響を与えないようにする
    log_window.protocol("WM_DELETE_WINDOW", log_window.destroy) 

    # Toplevelウィンドウで独自のmainloopを呼び出すと、メインアプリケーションのmainloopと競合する可能性があります。
    # 通常は、メインアプリケーションのmainloopが実行されている状態で、Toplevelを直接表示します。
    # テスト環境ではこのmainloop()はモックされるか、GUIテストフレームワークが処理します。
    # log_window.mainloop() # Toplevelウィンドウの独自のmainloopは避けるべきだが、簡易表示のため使用
