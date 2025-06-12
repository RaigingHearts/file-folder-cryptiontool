# file-folder-cryptiontool\main.py

# モジュール識別子: main.py # コピーペースト作業での識別用。除去しないこと

"""
メインアプリケーションスクリプト。
Tkinter GUIを構築し、ファイル/フォルダの暗号化・復号化とテキスト文章の暗号化・復号化の機能を提供する。
モジュールパックの各モジュールを統合し、ユーザーインタラクションを処理する。

汎用性：低 / モジュールタイプ：メインアプリケーションスクリプト

利用したいPythonスクリプトへインポートして利用可能: (通常は直接実行される)

メソッド構成:
├── "__init__": アプリケーションの初期設定、GUIウィジェットの作成、設定とログのロード
├── "_setup_path": PyInstaller環境と開発環境の両方でモジュールパスを正しく設定
├── "_setup_logging": ロギング機能の初期設定
├── "_load_settings": JSON形式の設定ファイルをロード
├── "_save_settings": JSON形式の設定ファイルを保存
├── "_on_closing": ウィンドウクローズ時の処理
├── "_create_widgets": GUIの各ウィジェットを作成し、レイアウトを設定
├── "_on_file_key_method_changed": ファイル/フォルダ処理のキー方式変更時のUI調整と警告表示
├── "_on_text_key_method_changed": テキスト処理のキー方式変更時のUI調整と警告表示
├── "_browse_file_folder_target": ファイルまたはフォルダ選択ダイアログを開く
├── "_execute_file_folder_process": ファイル/フォルダの暗号化・復号化処理を実行
├── "_process_single_file": 単一ファイルの暗号化/復号化ロジック
├── "_process_directory": ディレクトリ内のファイルの暗号化/復号化ロジック
├── "_execute_text_process": テキスト文章の暗号化・復号化処理を実行
├── "_update_output_text_area": テキスト出力エリアの更新
コピペ編集用罫線 '━┃┏┓┛┗┣┳┫┻╋' '─│┌┐┘└├┬┤┴┼'
"""

import json
import os
import shutil
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# PyInstallerでビルドされる場合とスクリプトとして実行される場合の両方に対応
# アプリケーションのルートディレクトリをsys.pathに追加してモジュールをインポート可能にする
if getattr(sys, 'frozen', False):
    # 実行ファイルのパスを基準にモジュールを探す（PyInstallerの場合）
    # .exeと同じ階層にmodulesがある場合を想定
    PROJECT_ROOT = os.path.dirname(sys.executable)
else:
    # スクリプトのディレクトリを基準にモジュールを探す
    PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# PROJECT_ROOT がまだ sys.path に追加されていない場合のみ追加
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# 自作モジュールのインポート (isort のルールに従い、標準ライブラリ、サードパーティ、自作モジュール の順に配置)
import appconfig
import crypt_handler  # アプリケーション固有のサブスクリプト
from modules import (  # appsettings, secure_settingsmanager, datahandlerは必要に応じて追加
    asynctasks, fileoperations, loggerconfig, logmessages, notifications,
    securedata, settingsmanager)

# logger_config から log_message を直接取得
log_message = logmessages._get_logmessages_log_handling()


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{appconfig.APPNAME} - {appconfig.APPVERSION}")
        self.geometry("900x700") # ウィンドウサイズを調整
        self.option_add('*tearOff', tk.FALSE) # メニューのティアオフを無効にする

        self.target_path = tk.StringVar(value="") # ファイル/フォルダ処理用
        self.file_mode = tk.StringVar(value="e") # ファイル/フォルダ処理用モード
        self.file_key_method = tk.StringVar(value=appconfig.DEFAULT_SETTINGS["file_default_key_method"]) # ファイル/フォルダ処理用キー方式
        self.password_input = tk.StringVar(value="") # パスワード入力用（ファイル・テキスト共通）

        self.text_mode = tk.StringVar(value="e") # テキスト処理用モード
        self.text_key_method = tk.StringVar(value=appconfig.DEFAULT_SETTINGS["text_default_key_method"]) # テキスト処理用キー方式

        self.settings_manager = settingsmanager#.SettingsManager(
        #     appconfig.SETTINGS_FILE_PATH,
        #     appconfig.DEFAULT_SETTINGS,
        #     log_message
        # )
        self.settings = self.settings_manager.load_settings()

        self._setup_logging()
        self._load_initial_settings() # 既存の設定をUIに反映
        self._create_widgets()
        self._setup_layout()

        # Appdataフォルダが存在しない場合は作成
        if not os.path.exists(appconfig.APPDATA_DIRPATH):
            os.makedirs(appconfig.APPDATA_DIRPATH)
            log_message('info', f"Appdataディレクトリを作成しました: {appconfig.APPDATA_DIRPATH}")

        self.protocol("WM_DELETE_WINDOW", self._on_closing) # ウィンドウクローズ時の処理

    def _setup_logging(self):
        """ロギング機能を初期化する"""
        # loggerconfig.py で既に初期化されているため、ここではメインのログレベルを設定する
        # logging.getLogger(appconfig.APP_NAME).setLevel(logging.INFO)
        pass # loggerconfig.py がログ設定を管理するため、ここでは特別な処理は不要

    def _load_initial_settings(self):
        """ロードされた設定をGUIウィジェットに反映する"""
        # ファイル･フォルダ処理用
        self.target_path.set(self.settings.get("last_target_path", ""))
        self.file_mode.set(self.settings.get("file_default_mode", "e"))
        self.file_key_method.set(self.settings.get("file_default_key_method", "password"))
        # テキスト文章処理用
        self.text_mode.set(self.settings.get("text_default_mode", "e"))
        self.text_key_method.set(self.settings.get("text_default_key_method", "password"))
        log_message('info', "初期設定をロードしました。")

    def _on_closing(self):
        """ウィンドウが閉じられるときの処理"""
        # ファイル･フォルダ処理用
        self.settings["last_target_path"] = self.target_path.get()
        self.settings["file_default_mode"] = self.file_mode.get()
        self.settings["file_default_key_method"] = self.file_key_method.get()
        # テキスト文章処理用
        self.settings["text_default_mode"] = self.file_mode.get()
        self.settings["text_default_key_method"] = self.file_key_method.get()
        self.settings_manager.save_settings(self.settings)
        log_message('info', "アプリケーションを閉じます。")
        self.destroy()

    def _create_widgets(self):
        """GUIウィジェットを作成し、配置する"""

        # --- ファイル・フォルダ処理セクション ---
        file_folder_frame = tk.LabelFrame(self, text="ファイル/フォルダの暗号化・復号化", padx=10, pady=10)
        file_folder_frame.pack(fill=tk.X, padx=10, pady=5)

        # ファイル/フォルダモード選択
        mode_select_frame_ff = tk.Frame(file_folder_frame)
        mode_select_frame_ff.pack(fill=tk.X, pady=(0, 5))
        tk.Label(mode_select_frame_ff, text="モード:").pack(side=tk.LEFT, padx=(0, 5))
        tk.Radiobutton(mode_select_frame_ff, text="暗号化", variable=self.file_mode, value="e").pack(side=tk.LEFT, padx=(0, 10))
        tk.Radiobutton(mode_select_frame_ff, text="復号化", variable=self.file_mode, value="d").pack(side=tk.LEFT, padx=(0, 20))

        # ファイル/フォルダキー生成方式選択
        key_method_frame_ff = tk.Frame(file_folder_frame)
        key_method_frame_ff.pack(fill=tk.X, pady=(0, 5))
        tk.Label(key_method_frame_ff, text="キー方式:").pack(side=tk.LEFT, padx=(0, 5))
        self.file_key_method_menu = ttk.OptionMenu(
            key_method_frame_ff, self.file_key_method, self.file_key_method.get(),
            *appconfig.FIFO_KEYMETHODS.values(),
            command=self._on_file_key_method_changed
        )
        self.file_key_method_menu.pack(side=tk.LEFT, padx=(0, 20))

        # ファイル/フォルダパスワード入力 (初期は非表示)
        self.file_password_label = tk.Label(key_method_frame_ff, text="パスワード:")
        self.file_password_entry = tk.Entry(key_method_frame_ff, textvariable=self.password_input, show="*")
        
        # ファイル/フォルダターゲット選択と実行
        target_action_frame_ff = tk.Frame(file_folder_frame)
        target_action_frame_ff.pack(fill=tk.X, pady=(0, 5))
        tk.Entry(target_action_frame_ff, textvariable=self.target_path, width=40).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 10))
        tk.Button(target_action_frame_ff, text="選択", command=self._browse_file_folder_target).pack(side=tk.LEFT, padx=(0, 5))
        tk.Button(target_action_frame_ff, text="実行", command=self._execute_file_folder_process).pack(side=tk.LEFT)

        # --- テキスト文章処理セクション (DeepL風UI) ---
        text_process_frame = tk.LabelFrame(self, text="テキスト文章の暗号化・復号化", padx=10, pady=10)
        text_process_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # テキストモード選択
        mode_select_frame_txt = tk.Frame(text_process_frame)
        mode_select_frame_txt.pack(fill=tk.X, pady=(0, 5))
        tk.Label(mode_select_frame_txt, text="モード:").pack(side=tk.LEFT, padx=(0, 5))
        tk.Radiobutton(mode_select_frame_txt, text="暗号化", variable=self.text_mode, value="e").pack(side=tk.LEFT, padx=(0, 10))
        tk.Radiobutton(mode_select_frame_txt, text="復号化", variable=self.text_mode, value="d").pack(side=tk.LEFT, padx=(0, 20))

        # テキストキー生成方式選択
        key_method_frame_txt = tk.Frame(text_process_frame)
        key_method_frame_txt.pack(fill=tk.X, pady=(0, 5))
        tk.Label(key_method_frame_txt, text="キー方式:").pack(side=tk.LEFT, padx=(0, 5))
        self.text_key_method_menu = ttk.OptionMenu(
            key_method_frame_txt, self.text_key_method, self.text_key_method.get(),
            *appconfig.TEXT_KEYMETHODS.values(),
            command=self._on_text_key_method_changed
        )
        self.text_key_method_menu.pack(side=tk.LEFT, padx=(0, 20))

        # テキストパスワード入力 (初期は非表示)
        self.text_password_label = tk.Label(key_method_frame_txt, text="パスワード:")
        self.text_password_entry = tk.Entry(key_method_frame_txt, textvariable=self.password_input, show="*")
        
        # テキスト入力・出力エリア
        text_areas_frame = tk.Frame(text_process_frame)
        text_areas_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))

        # 入力テキストエリア
        input_text_container = tk.Frame(text_areas_frame)
        input_text_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        tk.Label(input_text_container, text="入力テキスト:").pack(side=tk.TOP, anchor=tk.W)
        self.input_text_area = tk.Text(input_text_container, wrap=tk.WORD, height=8, width=35)
        self.input_text_area.pack(fill=tk.BOTH, expand=True)

        # 出力テキストエリア
        output_text_container = tk.Frame(text_areas_frame)
        output_text_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        tk.Label(output_text_container, text="出力テキスト:").pack(side=tk.TOP, anchor=tk.W)
        self.output_text_area = tk.Text(output_text_container, wrap=tk.WORD, height=8, width=35, state=tk.DISABLED) # 読み取り専用
        self.output_text_area.pack(fill=tk.BOTH, expand=True)

        # テキスト処理実行ボタン
        tk.Button(text_process_frame, text="テキスト処理実行", command=self._execute_text_process).pack(pady=5)

        # --- 通知領域 ---
        # 処理結果のステータスバー
        self.status_bar = tk.Label(self, text="準備完了", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        # 初期状態でのパスワード入力フィールドの表示/非表示を更新
        self._on_file_key_method_changed(self.file_key_method.get())
        self._on_text_key_method_changed(self.text_key_method.get())


    def _setup_layout(self):
        """ウィジェットの配置（必要に応じて調整）"""
        # `pack`マネージャーを使用しているため、_create_widgets内で大部分の配置が行われます。
        # 必要に応じて、Gridマネージャーなどに変更し、より詳細なレイアウト制御が可能です。
        pass

    def _on_file_key_method_changed(self, selected_method_display_name: str):
        """ファイル/フォルダ処理のキー生成方式が変更されたときの処理"""
        selected_method_key = next(
            (k for k, v in appconfig.FIFO_KEYMETHODS.items() if v == selected_method_display_name), None
        )
        
        if selected_method_key == "password":
            self.file_password_label.pack(side=tk.LEFT, padx=(0, 5))
            self.file_password_entry.pack(side=tk.LEFT, padx=(0, 20))
        else:
            self.file_password_label.pack_forget()
            self.file_password_entry.pack_forget()
        
        if selected_method_key == "public_key":
            notifications.show_warning(
                "注意: 公開鍵暗号 (RSA)",
                "公開鍵暗号（RSA）は短いデータ（例: 暗号化キー）の暗号化には適していますが、大容量ファイルの直接的な暗号化には向いていません。\n通常は、AESキーをRSAで暗号化し、そのAESキーでファイルを暗号化するハイブリッド方式が推奨されます。",
                parent=self
            )
        log_message('info', f"ファイル処理のキー方式が変更されました: {selected_method_display_name}")

    def _on_text_key_method_changed(self, selected_method_display_name: str):
        """テキスト処理のキー生成方式が変更されたときの処理"""
        selected_method_key = next(
            (k for k, v in appconfig.TEXT_KEYMETHODS.items() if v == selected_method_display_name), None
        )
        
        if selected_method_key == "password":
            self.text_password_label.pack(side=tk.LEFT, padx=(0, 5))
            self.text_password_entry.pack(side=tk.LEFT, padx=(0, 20))
        else:
            self.text_password_label.pack_forget()
            self.text_password_entry.pack_forget()

        if selected_method_key == "public_key":
            notifications.show_warning(
                "注意: 公開鍵暗号 (RSA)",
                "公開鍵暗号（RSA）は短いテキストの暗号化には使用できますが、非常に長いテキストやバイナリデータの直接的な暗号化には向いていません。\nより大きなデータには、AESキーをRSAで暗号化し、そのAESキーでデータを暗号化するハイブリッド方式が推奨されます。",
                parent=self
            )
        log_message('info', f"テキスト処理のキー方式が変更されました: {selected_method_display_name}")

    def _browse_file_folder_target(self):
        """ファイルまたはフォルダを選択するダイアログを開く"""
        initial_dir = self.settings.get("last_target_path", os.path.expanduser("~"))
        
        # ファイル選択ダイアログ
        file_path = filedialog.askopenfilename(initialdir=initial_dir)
        if file_path:
            self.target_path.set(file_path)
            log_message('info', f"ファイル選択: {file_path}")
            self.settings["last_target_path"] = os.path.dirname(file_path) # 親ディレクトリを保存
            return

        # ファイルが選択されなかった場合、フォルダ選択ダイアログ
        folder_path = filedialog.askdirectory(initialdir=initial_dir)
        if folder_path:
            self.target_path.set(folder_path)
            log_message('info', f"フォルダ選択: {folder_path}")
            self.settings["last_target_path"] = folder_path # フォルダパスを保存

    def _execute_file_folder_process(self):
        """ファイル/フォルダの暗号化・復号化処理を実行する"""
        target = self.target_path.get()
        mode = self.file_mode.get()
        key_method_display = self.file_key_method.get()
        password = self.password_input.get() # パスワードは共通で利用

        # 表示名から内部キー名に変換
        selected_key_method_internal = next((k for k, v in appconfig.FIFO_KEYMETHODS.items() if v == key_method_display), None)
        
        if not target:
            notifications.show_warning("入力エラー", "ファイルまたはディレクトリを選択してください。", parent=self)
            log_message('warning', "ファイル/フォルダ処理: ターゲットパスが未選択です。")
            return
        
        if selected_key_method_internal == "password" and not password:
            notifications.show_warning("入力エラー", "パスワードを入力してください。", parent=self)
            log_message('warning', "ファイル/フォルダ処理: パスワードが未入力です。")
            return

        self.status_bar.config(text="ファイル/フォルダ処理中...")
        log_message('info', f"ファイル/フォルダ処理開始: モード={mode}, ターゲット={target}, キー方式={selected_key_method_internal}")
        
        # 非同期処理で実行することを推奨（GUIフリーズ回避のため）
        # asynctasks.run_in_thread(self._process_file_folder_task, target, mode, selected_key_method_internal, password)
        # 簡易的に同期処理で実装
        try:
            if os.path.isfile(target):
                self._process_single_file(target, mode, selected_key_method_internal, password)
            elif os.path.isdir(target):
                self._process_directory(target, mode, selected_key_method_internal, password)
            else:
                notifications.show_error("エラー", "無効なファイルまたはディレクトリパスです。", parent=self)
                log_message('error', f"ファイル/フォルダ処理: 無効なターゲットパス '{target}'。")
                return
            
            self.status_bar.config(text="ファイル/フォルダ処理完了")
            log_message('info', "ファイル/フォルダ処理が正常に完了しました。")
            notifications.show_info("完了", "ファイル/フォルダの処理が完了しました。", parent=self)

        except Exception as e:
            self.status_bar.config(text=f"エラー: {e}")
            log_message('error', f"ファイル/フォルダ処理中にエラーが発生しました: {e}", exc_info=True)
            notifications.show_error("エラー", f"ファイル/フォルダの処理中にエラーが発生しました。\n{e}", parent=self)

    # 実際にファイル/フォルダを処理するタスク（非同期化の検討）
    def _process_file_folder_task(self, target, mode, key_method, password):
        """ファイル/フォルダ処理の実際のロジック（非同期実行用）"""
        # この関数はGUIスレッドとは別のスレッドで実行されることを想定
        # GUIの更新は `self.after` を使用してメインスレッドに戻す必要がある
        try:
            if os.path.isfile(target):
                self._process_single_file(target, mode, key_method, password)
            elif os.path.isdir(target):
                self._process_directory(target, mode, key_method, password)
            else:
                self.after(0, notifications.show_error, "エラー", "無効なファイルまたはディレクトリパスです。", self)
                log_message('error', f"ファイル/フォルダ処理: 無効なターゲットパス '{target}'。")
                return
            
            self.after(0, self.status_bar.config, {"text": "ファイル/フォルダ処理完了"})
            log_message('info', "ファイル/フォルダ処理が正常に完了しました。")
            self.after(0, notifications.show_info, "完了", "ファイル/フォルダの処理が完了しました。", self)

        except Exception as e:
            self.after(0, self.status_bar.config, {"text": f"エラー: {e}"})
            log_message('error', f"ファイル/フォルダ処理中にエラーが発生しました: {e}", exc_info=True)
            self.after(0, notifications.show_error, "エラー", f"ファイル/フォルダの処理中にエラーが発生しました。\n{e}", self)

    def _process_single_file(self, file_path: str, mode: str, key_method: str, password: str):
        """単一ファイルの処理（暗号化/復号化）"""
        output_dir = os.path.dirname(file_path)
        base_name = os.path.basename(file_path)
        
        output_subdir_name = ""
        if mode == 'e':
            output_subdir_name = base_name + appconfig.ENCRYPTED_SUFFIX
        elif mode == 'd':
            output_subdir_name = base_name + appconfig.DECRYPTED_SUFFIX
        else:
            raise ValueError("無効なモードです。")

        output_subdir = os.path.join(output_dir, output_subdir_name)

        if not os.path.exists(output_subdir):
            os.makedirs(output_subdir)
            log_message('info', f"出力ディレクトリを作成しました: {output_subdir}")
        
        output_file_path = os.path.join(output_subdir, base_name)
        fileoperations.copy_file(file_path, output_file_path) # modules.fileoperations を使用

        try:
            if mode == 'e':
                if key_method == "password":
                    crypt_handler.encrypt_file_with_password(output_file_path, password)
                elif key_method == "key_file":
                    # TODO: AESキーファイルを使ったファイル暗号化ロジック
                    notifications.show_warning("未実装", "キーファイルによるファイル暗号化は未実装です。", parent=self)
                    raise NotImplementedError("キーファイルによるファイル暗号化は未実装")
                elif key_method == "public_key":
                    # TODO: 公開鍵暗号化ロジック (ハイブリッド方式推奨)
                    notifications.show_warning("未実装", "公開鍵によるファイル暗号化は未実装です。", parent=self)
                    raise NotImplementedError("公開鍵によるファイル暗号化は未実装")
                log_message('info', f"ファイルを暗号化しました: {file_path} -> {output_file_path}")
            elif mode == 'd':
                if key_method == "password":
                    crypt_handler.decrypt_file_with_password(output_file_path, password)
                elif key_method == "key_file":
                    # TODO: AESキーファイルを使ったファイル復号化ロジック
                    notifications.show_warning("未実装", "キーファイルによるファイル復号化は未実装です。", parent=self)
                    raise NotImplementedError("キーファイルによるファイル復号化は未実装")
                elif key_method == "public_key":
                    # TODO: 秘密鍵復号化ロジック (ハイブリッド方式推奨)
                    notifications.show_warning("未実装", "秘密鍵によるファイル復号化は未実装です。", parent=self)
                    raise NotImplementedError("秘密鍵によるファイル復号化は未実装")
                log_message('info', f"ファイルを復号化しました: {file_path} -> {output_file_path}")
        except Exception as e:
            log_message('error', f"ファイル '{file_path}' の処理に失敗しました: {e}")
            raise # GUIの処理でキャッチするために再スロー

    def _process_directory(self, directory_path: str, mode: str, key_method: str, password: str):
        """ディレクトリ内の全ファイルの処理（暗号化/復号化）"""
        base_dir_name = os.path.basename(directory_path)

        output_base_dir = ""
        if mode == 'e':
            output_base_dir = directory_path + appconfig.ENCRYPTED_SUFFIX
        elif mode == 'd':
            output_base_dir = directory_path + appconfig.DECRYPTED_SUFFIX
        else:
            raise ValueError("無効なモードです。")

        # 出力ディレクトリ構造を元ディレクトリと同じにする
        if os.path.exists(output_base_dir):
            try:
                # 既存の出力ディレクトリを削除（注意：データが失われる可能性があります）
                shutil.rmtree(output_base_dir) 
                log_message('warning', f"既存の出力ディレクトリを削除しました: {output_base_dir}")
            except OSError as e:
                log_message('error', f"既存の出力ディレクトリ '{output_base_dir}' の削除に失敗しました: {e}")
                notifications.show_error("エラー", f"既存の出力ディレクトリの削除に失敗しました。\n{e}", parent=self)
                return False # 処理を中断

        try:
            # ディレクトリ構造をコピー（dirs_exist_ok=True は使用しない方が安全、上記でrmtreeしているため）
            shutil.copytree(directory_path, output_base_dir)
            log_message('info', f"出力ディレクトリ構造を作成しました: {output_base_dir}")
        except Exception as e:
            log_message('error', f"ディレクトリ '{directory_path}' のコピーに失敗しました: {e}")
            notifications.show_error("エラー", f"ディレクトリのコピーに失敗しました。\n{e}", parent=self)
            return False # 処理を中断


        files = fileoperations.get_files_in_directory(output_base_dir) # modules.fileoperations を使用
        
        results_output = []
        for file in files:
            relative_path = os.path.relpath(file, output_base_dir) # ログ表示用に相対パスを取得
            try:
                if mode == 'e':
                    if key_method == "password":
                        crypt_handler.encrypt_file_with_password(file, password)
                    elif key_method == "key_file" or key_method == "public_key":
                        raise NotImplementedError("キーファイル/公開鍵方式でのファイル暗号化は未実装です。")
                    log_message('info', f"ファイルを暗号化しました: {relative_path}")
                    results_output.append(f"'{relative_path}' が暗号化されました。")
                elif mode == 'd':
                    if key_method == "password":
                        crypt_handler.decrypt_file_with_password(file, password)
                    elif key_method == "key_file" or key_method == "public_key":
                        raise NotImplementedError("キーファイル/公開鍵方式でのファイル復号化は未実装です。")
                    log_message('info', f"ファイルを復号化しました: {relative_path}")
                    results_output.append(f"'{relative_path}' が復号化されました。")
            except Exception as e:
                log_message('error', f"ファイル '{file}' の処理に失敗しました: {e}")
                results_output.append(f"エラー: '{relative_path}' の処理中に問題が発生しました。 {e}")
        
        # テキストエリアには、ディレクトリ処理のサマリーを表示
        self._update_output_text_area("\n".join(results_output))


    def _execute_text_process(self):
        """テキスト文章の暗号化・復号化処理を実行する"""
        input_text = self.input_text_area.get(1.0, tk.END).strip()
        mode = self.text_mode.get()
        key_method_display = self.text_key_method.get()
        password = self.password_input.get() # パスワードはファイル処理と共有

        # 表示名から内部キー名に変換
        selected_key_method_internal = next((k for k, v in appconfig.TEXT_KEYMETHODS.items() if v == key_method_display), None)

        if not input_text:
            notifications.show_warning("入力エラー", "テキストを入力してください。", parent=self)
            log_message('warning', "テキスト処理: 入力テキストが空です。")
            return
        
        if selected_key_method_internal == "password" and not password:
            notifications.show_warning("入力エラー", "パスワードを入力してください。", parent=self)
            log_message('warning', "テキスト処理: パスワードが未入力です。")
            return
        
        self.status_bar.config(text="テキスト処理中...")
        log_message('info', f"テキスト処理開始: モード={mode}, キー方式={selected_key_method_internal}")

        # 非同期処理で実行することを推奨
        # asynctasks.run_in_thread(self._process_text_task, input_text, mode, selected_key_method_internal, password)
        # 簡易的に同期処理で実装
        try:
            processed_text = ""
            if mode == 'e':
                if selected_key_method_internal == "password":
                    processed_text = crypt_handler.encrypt_text_with_password(input_text, password)
                elif selected_key_method_internal == "key_file":
                    # TODO: AESキーファイルを使ったテキスト暗号化
                    notifications.show_warning("未実装", "キーファイル事前生成型 (テキスト) は未実装です。", parent=self)
                    return
                elif selected_key_method_internal == "public_key":
                    # TODO: RSA公開鍵を使ったテキスト暗号化
                    notifications.show_warning("未実装", "公開鍵暗号型 (テキスト) は未実装です。", parent=self)
                    return
                log_message('info', "テキストが暗号化されました。")
            elif mode == 'd':
                if selected_key_method_internal == "password":
                    processed_text = crypt_handler.decrypt_text_with_password(input_text, password)
                elif selected_key_method_internal == "key_file":
                    # TODO: AESキーファイルを使ったテキスト復号化
                    notifications.show_warning("未実装", "キーファイル事前生成型 (テキスト) は未実装です。", parent=self)
                    return
                elif selected_key_method_internal == "public_key":
                    # TODO: RSA秘密鍵を使ったテキスト復号化
                    notifications.show_warning("未実装", "公開鍵暗号型 (テキスト) は未実装です。", parent=self)
                    return
                log_message('info', "テキストが復号化されました。")
            
            self._update_output_text_area(processed_text)
            self.status_bar.config(text="テキスト処理完了")
            notifications.show_info("完了", "テキストの処理が完了しました。", parent=self)

        except Exception as e:
            self.status_bar.config(text=f"エラー: {e}")
            log_message('error', f"テキスト処理中にエラーが発生しました: {e}", exc_info=True)
            notifications.show_error("エラー", f"テキストの処理中にエラーが発生しました。\n{e}", parent=self)

    # 実際にテキストを処理するタスク（非同期化の検討）
    def _process_text_task(self, input_text, mode, key_method, password):
        """テキスト処理の実際のロジック（非同期実行用）"""
        try:
            processed_text = ""
            if mode == 'e':
                if key_method == "password":
                    processed_text = crypt_handler.encrypt_text_with_password(input_text, password)
                # elif key_method == "key_file": ...
                # elif key_method == "public_key": ...
            elif mode == 'd':
                if key_method == "password":
                    processed_text = crypt_handler.decrypt_text_with_password(input_text, password)
                # elif key_method == "key_file": ...
                # elif key_method == "public_key": ...
            
            self.after(0, self._update_output_text_area, processed_text)
            self.after(0, self.status_bar.config, {"text": "テキスト処理完了"})
            self.after(0, notifications.show_info, "完了", "テキストの処理が完了しました。", self)

        except Exception as e:
            self.after(0, self.status_bar.config, {"text": f"エラー: {e}"})
            log_message('error', f"テキスト処理中にエラーが発生しました: {e}", exc_info=True)
            self.after(0, notifications.show_error, "エラー", f"テキストの処理中にエラーが発生しました。\n{e}", self)

    def _update_output_text_area(self, text_content: str):
        """出力テキストエリアを更新する (読み取り専用)"""
        self.output_text_area.config(state=tk.NORMAL)
        self.output_text_area.delete(1.0, tk.END)
        self.output_text_area.insert(tk.END, text_content)
        self.output_text_area.config(state=tk.DISABLED)

# main関数
if __name__ == "__main__":
    app = Application()
    app.mainloop()