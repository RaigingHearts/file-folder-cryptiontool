# file-folder-cryptiontool\main.py

import json
import logging
import os
import shutil
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# PyInstallerでビルドされる場合とスクリプトとして実行される場合の両方に対応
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
import crypt_filefolder
import crypt_text
from modules import (appsettings, asynctasks, datahandler, fileoperations,
                     loggerconfig, logmessages, notifications,
                     secure_settingsmanager, securedata, settingsmanager)

# logger_config から log_message を直接取得
log_message = logmessages._get_logmessages_log_handling()

class Application(tk.Tk):
    """
    ファイル・フォルダとテキスト文章の暗号化・復号化を行うTkinter GUIアプリケーション。
    DeepL翻訳風のUIをテキスト処理にのみ適用し、通知領域を分離する。
    """
    def __init__(self):
        """
        アプリケーションの初期化。
        GUIの構築、設定の読み込み、ロギングの設定を行う。
        """
        super().__init__()
        self.title(f"{appconfig.APPNAME} - {appconfig.APPVERSION}")
        self.geometry("900x700") # ウィンドウサイズを調整
        self.resizable(True, True) # ウィンドウサイズ変更を許可

        # アプリケーションの状態変数
        self.file_target_path = tk.StringVar(value="")
        self.file_mode = tk.StringVar(value=appconfig.DEFAULT_SETTINGS["file_default_mode"])
        self.file_key_method = tk.StringVar(value=appconfig.DEFAULT_SETTINGS["file_default_key_method"])
        
        self.text_input_content = tk.StringVar(value="") # テキストエリアの入力用
        self.text_output_content = tk.StringVar(value="") # テキストエリアの出力用
        self.text_mode = tk.StringVar(value=appconfig.DEFAULT_SETTINGS["text_default_mode"])
        self.text_key_method = tk.StringVar(value=appconfig.DEFAULT_SETTINGS["text_default_key_method"])
        
        self.file_password_input = tk.StringVar(value="") # ファイル･フォルダ処理用パスワード
        self.text_password_input = tk.StringVar(value="") # テキスト処理用パスワード

        # アプリケーション設定を管理する辞書
        self.settings = appconfig.DEFAULT_SETTINGS.copy()

        self.check_appdata_path()
        self._load_settings()
        self._create_widgets()
        self._setup_layout()

        # ウィンドウクローズ時の処理を設定
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

        log_message('info', "アプリケーションが起動しました。")

    def check_appdata_path(self) -> bool:
        """
        アプリケーションデータの格納ディレクトリが存在するか確認し、なければ作成する。
        成功した場合はTrueを、失敗した場合はFalseを返す。
        """
        # Appdataフォルダが存在しない場合は作成
        if not os.path.exists(appconfig.APPDATA_DIRPATH):
            try:
                os.makedirs(appconfig.APPDATA_DIRPATH)
                log_message('info', f"アプリケーションデータディレクトリ '{appconfig.APPDATA_DIRNAME}' を作成しました。")
                return True
            except OSError as e:
                log_message('error', f"アプリケーションデータディレクトリ '{appconfig.APPDATA_DIRNAME}' の作成中にエラーが発生しました: {e}", exc_info=True)
                return False
        else:
            # ディレクトリが存在する場合でもログを出すのは冗長なので、今回は削除。
            # ログメッセージはテスト時に確認するため、機能的には不要。
            # log_message('info', f"アプリケーションデータディレクトリ '{appconfig.APPDATA_DIRNAME}' はすでに存在します。")
            return True

    def _load_settings(self):
        """
        設定ファイルをJSON形式で読み込む。
        ファイルが存在しない場合はデフォルト設定を使用し、保存する。
        """
        loaded_settings = settingsmanager.load_settings()
        self.settings.update(loaded_settings)
        
        # GUI変数に設定を反映
        # ファイル･フォルダ処理デフォルト設定
        self.file_target_path.set(self.settings.get("last_target_path", ""))
        self.file_mode.set(self.settings.get("file_default_mode", "e"))
        self.file_key_method.set(self.settings.get("file_default_key_method", "password"))
        # テキスト処理デフォルト設定
        self.text_mode.set(self.settings.get("text_default_mode", "e"))
        self.text_key_method.set(self.settings.get("text_default_key_method", "password"))

        log_message('info', f"設定を {appconfig.SETTINGS_FILEPATH} から読み込みました。")

    def _save_settings(self):
        """
        現在の設定をJSON形式でファイルに保存する。
        """
        # ファイル･フォルダ処理設定
        self.settings["last_target_path"] = self.file_target_path.get()
        self.settings["file_default_mode"] = self.file_mode.get()
        self.settings["file_default_key_method"] = self.file_key_method.get()
        # テキスト処理設定
        self.settings["text_default_mode"] = self.text_mode.get()
        self.settings["text_default_key_method"] = self.text_key_method.get()

        settingsmanager.save_settings(self.settings)
        log_message('info', f"設定を {appconfig.SETTINGS_FILEPATH} に保存しました。")

    def _on_closing(self):
        """
        ウィンドウが閉じられるときの処理。
        設定を保存し、アプリケーションを終了する。
        """
        self._save_settings()
        log_message('info', "アプリケーションを終了します。")
        self.destroy()

    def _create_widgets(self):
        """
        GUIウィジェットを作成し、配置する。
        ファイル・フォルダ処理セクションとテキスト文章処理セクションに分離。
        """
        # --- ファイル・フォルダ処理セクション ---
        file_folder_frame = tk.LabelFrame(self, text="ファイル/フォルダの暗号化・復号化", padx=10, pady=10)
        file_folder_frame.pack(fill=tk.X, padx=10, pady=5)

        # ファイル/フォルダモード選択
        mode_frame_file = tk.Frame(file_folder_frame)
        mode_frame_file.pack(fill=tk.X, pady=(0, 5))
        tk.Label(mode_frame_file, text="モード:").pack(side=tk.LEFT, padx=(0, 5))
        tk.Radiobutton(mode_frame_file, text="暗号化", variable=self.file_mode, value="e").pack(side=tk.LEFT, padx=(0, 10))
        tk.Radiobutton(mode_frame_file, text="復号化", variable=self.file_mode, value="d").pack(side=tk.LEFT, padx=(0, 20))

        # ファイル/フォルダキー生成方式選択
        key_frame_file = tk.Frame(file_folder_frame)
        key_frame_file.pack(fill=tk.X, pady=(0, 5))
        tk.Label(key_frame_file, text="キー方式:").pack(side=tk.LEFT, padx=(0, 5))
        self.file_key_method_menu = ttk.OptionMenu(
            key_frame_file, self.file_key_method, self.file_key_method.get(),
            *appconfig.FIFO_KEYMETHODS,
            command=self._on_file_key_method_changed
        )
        self.file_key_method_menu.pack(side=tk.LEFT, padx=(0, 20))

        # ファイル/フォルダパスワード入力 (キー方式がパスワードの場合のみ表示)
        self.file_password_label = tk.Label(key_frame_file, text="パスワード:")
        self.file_password_entry = tk.Entry(key_frame_file, textvariable=self.file_password_input, show="*")
        
        # ファイル/フォルダターゲット選択と実行ボタン
        target_frame_file = tk.Frame(file_folder_frame)
        target_frame_file.pack(fill=tk.X, pady=(0, 5))
        tk.Entry(target_frame_file, textvariable=self.file_target_path, width=50).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 10))
        tk.Button(target_frame_file, text="選択", command=self._browse_file_folder_target).pack(side=tk.LEFT, padx=(0, 5))
        tk.Button(target_frame_file, text="実行", command=self._execute_file_folder_process).pack(side=tk.LEFT)

        # --- テキスト文章処理セクション (DeepL風UI) ---
        text_process_frame = tk.LabelFrame(self, text="テキスト文章の暗号化・復号化", padx=10, pady=10)
        text_process_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # テキストモード選択
        mode_frame_text = tk.Frame(text_process_frame)
        mode_frame_text.pack(fill=tk.X, pady=(0,5))
        tk.Label(mode_frame_text, text="モード:").pack(side=tk.LEFT, padx=(0, 5))
        tk.Radiobutton(mode_frame_text, text="暗号化", variable=self.text_mode, value="e").pack(side=tk.LEFT, padx=(0, 10))
        tk.Radiobutton(mode_frame_text, text="復号化", variable=self.text_mode, value="d").pack(side=tk.LEFT, padx=(0, 20))

        # テキストキー生成方式選択
        key_frame_text = tk.Frame(text_process_frame)
        key_frame_text.pack(fill=tk.X, pady=(0, 5))
        tk.Label(key_frame_text, text="キー方式:").pack(side=tk.LEFT, padx=(0, 5))
        self.text_key_method_menu = ttk.OptionMenu(
            key_frame_text, self.text_key_method, self.text_key_method.get(),
            *appconfig.TEXT_KEYMETHODS,
            command=self._on_text_key_method_changed
        )
        self.text_key_method_menu.pack(side=tk.LEFT, padx=(0, 20))

        # テキストパスワード入力 (キー方式がパスワードの場合のみ表示)
        self.text_password_label = tk.Label(key_frame_text, text="パスワード:")
        self.text_password_entry = tk.Entry(key_frame_text, textvariable=self.text_password_input, show="*")
        
        # テキスト入力・出力エリア
        text_areas_frame = tk.Frame(text_process_frame)
        text_areas_frame.pack(fill=tk.BOTH, expand=True, pady=(5,0))

        # 入力エリア
        input_area_frame = tk.Frame(text_areas_frame)
        input_area_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        tk.Label(input_area_frame, text="入力テキスト:").pack(side=tk.TOP, anchor=tk.W)
        self.input_text_area = tk.Text(input_area_frame, wrap=tk.WORD, height=8, width=35)
        self.input_text_area.pack(fill=tk.BOTH, expand=True)
        self.input_text_area.bind("<KeyRelease>", self._update_text_input_var) # テキストエリアの変更をStringVarに反映

        # 出力エリア
        output_area_frame = tk.Frame(text_areas_frame)
        output_area_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        tk.Label(output_area_frame, text="出力テキスト:").pack(side=tk.TOP, anchor=tk.W)
        self.output_text_area = tk.Text(output_area_frame, wrap=tk.WORD, height=8, width=35, state=tk.DISABLED) # 読み取り専用
        self.output_text_area.pack(fill=tk.BOTH, expand=True)

        # テキスト処理実行ボタン
        tk.Button(text_process_frame, text="テキスト処理実行", command=self._execute_text_process).pack(pady=5)

        # --- 通知領域 ---
        self.status_bar = tk.Label(self, text="準備完了", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        # 初期状態でのパスワード入力フィールドの表示/非表示を更新
        self._on_file_key_method_changed(self.file_key_method.get())
        self._on_text_key_method_changed(self.text_key_method.get())

    def _setup_layout(self):
        """
        ウィジェットの配置を調整する。
        packマネージャーを使用しているため、ここでは特に何もしない。
        """
        pass

    def _update_text_input_var(self, event=None):
        """
        入力テキストエリアの内容をStringVarに同期する。
        """
        self.text_input_content.set(self.input_text_area.get(1.0, tk.END).strip())

    def _on_file_key_method_changed(self, selected_file_method_display_name):
        """
        ファイル/フォルダ処理のキー生成方式が変更されたときの処理。
        パスワード入力フィールドの表示を制御し、RSA利用時の注意喚起を行う。
        TODO: パスワードと公開鍵やPGP公開鍵の併用時のウィジェット制御
        TODO: 共通鍵と公開鍵やPGP公開鍵の併用時のウィジェット制御
        """
        selected_file_method_key = appconfig.KEYMETHODS_DICT.get(selected_file_method_display_name)
        
        if selected_file_method_key == "password":
            self.file_password_label.pack(side=tk.LEFT, padx=(0, 5))
            self.file_password_entry.pack(side=tk.LEFT, padx=(0, 20))
        elif selected_file_method_key == "AES":
            #TODO: 共通鍵の参照指定をするウィジェットの追加
            log_message('warning', "共通鍵の参照指定は未実装です。")
        elif selected_file_method_key == "RSA":
            #TODO: 公開鍵の参照指定をするウィジェットの追加
            log_message('warning', "公開鍵の参照指定は未実装です。")
        elif selected_file_method_key == "PGP":
            #TODO: PGP公開鍵の参照指定をするウィジェットの追加
            log_message('warning', "PGP公開鍵の参照指定は未実装です。")
        elif selected_file_method_key == "password_RSA":
            self.file_password_label.pack(side=tk.LEFT, padx=(0, 5))
            self.file_password_entry.pack(side=tk.LEFT, padx=(0, 20))
            #TODO: 公開鍵の参照指定をするウィジェットの追加
            log_message('warning', "公開鍵の参照指定は未実装です。")
        elif selected_file_method_key == "password_PGP":
            self.file_password_label.pack(side=tk.LEFT, padx=(0, 5))
            self.file_password_entry.pack(side=tk.LEFT, padx=(0, 20))
            #TODO: PGP公開鍵の参照指定をするウィジェットの追加
            log_message('warning', "PGPの参照指定は未実装です。")
        elif selected_file_method_key == "AES_RSA":
            #TODO: 共通鍵と公開鍵の参照指定をするウィジェットの追加
            log_message('warning', "共通鍵と公開鍵の参照指定は未実装です。")
        elif selected_file_method_key == "AES_PGP":
            #TODO: 共通鍵とPGP公開鍵の参照指定をするウィジェットの追加
            log_message('warning', "共通鍵とPGP公開鍵の参照指定は未実装です。")
        else:
            self.file_password_label.pack_forget()
            self.file_password_entry.pack_forget()

        if selected_file_method_key == "RSA":
            notifications.show_warning(
                "注意: 公開鍵暗号 (RSA)",
                "公開鍵暗号（RSA）は短いデータ（例: 暗号化キー）の暗号化には適していますが、大容量ファイルの直接的な暗号化には向いていません。\n通常は、AESキーをRSAで暗号化し、そのAESキーでファイルを暗号化するハイブリッド方式が推奨されます。",
                parent=self
            )

        if selected_file_method_key == "PGP":
            notifications.show_warning(
                "注意: 公開鍵暗号 (PGP)",
                "公開鍵暗号（PGP）は短いデータ（例: 暗号化キー）の暗号化には適していますが、大容量ファイルの直接的な暗号化には向いていません。\n通常は、AESキーをPGPで暗号化し、そのAESキーでファイルを暗号化するハイブリッド方式が推奨されます。",
                parent=self
            )
        log_message('info', f"ファイルキー方式が変更されました: {selected_file_method_display_name}")

    def _on_text_key_method_changed(self, selected_text_method_display_name):
        """
        テキスト文章処理のキー生成方式が変更されたときの処理。
        パスワード入力フィールドの表示を制御し、RSA利用時の注意喚起を行う。
        """
        selected_text_method_key = appconfig.KEYMETHODS_DICT.get(selected_text_method_display_name)
        
        if selected_text_method_key == "password":
            self.text_password_label.pack(side=tk.LEFT, padx=(0, 5))
            self.text_password_entry.pack(side=tk.LEFT, padx=(0, 20))
        elif selected_text_method_key == "AES":
            #TODO: 共通鍵の参照指定をするウィジェットの追加
            log_message('warning', "共通鍵の参照指定は未実装です。")
        elif selected_text_method_key == "RSA":
            #TODO: 公開鍵の参照指定をするウィジェットの追加
            log_message('warning', "公開鍵の参照指定は未実装です。")
        elif selected_text_method_key == "PGP":
            #TODO: PGP公開鍵の参照指定をするウィジェットの追加
            log_message('warning', "PGP公開鍵の参照指定は未実装です。")
        elif selected_text_method_key == "password_RSA":
            #TODO: パスワードと公開鍵の参照指定をするウィジェットの追加
            log_message('warning', "パスワードと公開鍵の参照指定は未実装です。")
        elif selected_text_method_key == "password_PGP":
            #TODO: パスワードとPGP公開鍵の参照指定をするウィジェットの追加
            log_message('warning', "パスワードとPGP公開鍵の参照指定は未実装です。")
        elif selected_text_method_key == "AES_RSA":
            #TODO: 共通鍵と公開鍵の参照指定をするウィジェットの追加
            log_message('warning', "共通鍵と公開鍵の参照指定は未実装です。")
        elif selected_text_method_key == "AES_PGP":
            #TODO: 共通鍵とPGP公開鍵の参照指定をするウィジェットの追加
            log_message('warning', "共通鍵とPGP公開鍵の参照指定は未実装です。")
        else:
            self.text_password_label.pack_forget()
            self.text_password_entry.pack_forget()

        if selected_text_method_key == "RSA":
            notifications.show_warning(
                "注意: 公開鍵暗号 (RSA)",
                "公開鍵暗号（RSA）は短いテキストの暗号化には使用できますが、非常に長いテキストやバイナリデータの直接的な暗号化には向いていません。\nより大きなデータには、AESキーをRSAで暗号化し、そのAESキーでデータを暗号化するハイブリッド方式が推奨されます。",
                parent=self
            )

        if selected_text_method_key == "PGP":
            notifications.show_warning(
                "注意: 公開鍵暗号 (PGP)",
                "公開鍵暗号（RSA）は短いテキストの暗号化には使用できますが、非常に長いテキストやバイナリデータの直接的な暗号化には向いていません。\nより大きなデータには、AESキーをPGPで暗号化し、そのAESキーでデータを暗号化するハイブリッド方式が推奨されます。",
                parent=self
            )
        log_message('info', f"テキストキー方式が変更されました: {selected_text_method_display_name}")

    def _browse_file_folder_target(self):
        """
        ファイルまたはフォルダを選択するダイアログを開き、選択されたパスを更新する。
        """
        path = None
        # まずファイル選択を試みる
        file_path = filedialog.askopenfilename(parent=self)
        if file_path:
            path = file_path
        else:
            # ファイルが選択されなかった場合、フォルダ選択を試みる
            folder_path = filedialog.askdirectory(parent=self)
            if folder_path:
                path = folder_path
        
        if path:
            self.file_target_path.set(path)
            self.settings["last_target_path"] = path # 最後に選択したパスを更新
            log_message('info', f"ターゲットを選択しました: {path}")
        else:
            log_message('info', "ターゲットの選択がキャンセルされました。")

    def _execute_file_folder_process(self):
        """
        ファイルまたはフォルダの暗号化・復号化処理を実行する。
        """
        file_target = self.file_target_path.get()
        file_mode = self.file_mode.get()
        file_key_method_display = self.file_key_method.get()
        file_password = self.file_password_input.get()

        selected_file_key_method_internal = next((v for k, v in appconfig.KEYMETHODS_DICT.items() if k == file_key_method_display), None)

        if not file_target:
            notifications.show_warning("入力エラー", "ファイルまたはディレクトリを選択してください。", parent=self)
            log_message('warning', "ファイル/フォルダ処理: ターゲットパスが未選択です。")
            return

        if selected_file_key_method_internal == "password" and not file_password:
            notifications.show_warning("入力エラー", "パスワードを入力してください。", parent=self)
            log_message('warning', "ファイル/フォルダ処理: パスワードが未入力です。")
            return

        self.status_bar.config(text="ファイル/フォルダ処理中...")
        log_message('info', f"ファイル/フォルダ処理開始: モード={file_mode}, ターゲット={file_target}, キー方式={selected_file_key_method_internal}")

        try:
            if os.path.isfile(file_target):
                self._process_single_file(file_target, file_mode, selected_file_key_method_internal, file_password)
            elif os.path.isdir(file_target):
                self._process_directory(file_target, file_mode, selected_file_key_method_internal, file_password)
            else:
                notifications.show_error("エラー", "無効なファイルまたはディレクトリパスです。", parent=self)
                log_message('error', f"ファイル/フォルダ処理: 無効なターゲットパス '{file_target}'。")
                return

            self.status_bar.config(text="ファイル/フォルダ処理完了")
            log_message('info', "ファイル/フォルダ処理が正常に完了しました。")
            notifications.show_info("完了", "ファイル/フォルダの処理が完了しました。", parent=self)

        except Exception as e:
            self.status_bar.config(text=f"エラー: {e}")
            log_message('error', f"ファイル/フォルダ処理中にエラーが発生しました: {e}", exc_info=True)
            notifications.show_error("エラー", f"ファイル/フォルダの処理中にエラーが発生しました。\n{e}", parent=self)

    def _process_single_file(self, file_path, file_mode, file_key_method, file_password):
        """
        単一ファイルを暗号化または復号化する。
        処理結果は新しいサブフォルダに保存される。
        """
        output_dir = os.path.dirname(file_path)
        base_name = os.path.basename(file_path)
        name, ext = os.path.splitext(base_name)

        if file_mode == 'e':
            output_subdir = os.path.join(output_dir, name + appconfig.ENCRYPTED_SUFFIX)
        elif file_mode == 'd':
            output_subdir = os.path.join(output_dir, name + appconfig.DECRYPTED_SUFFIX)
        else:
            raise ValueError("無効なモードです。")

        if not os.path.exists(output_subdir):
            os.makedirs(output_subdir)
            log_message('info', f"出力ディレクトリを作成しました: {output_subdir}")

        output_file_path = os.path.join(output_subdir, base_name)
        shutil.copy2(file_path, output_file_path) # 元ファイルをコピーしてから処理

        try:
            if file_mode == 'e':
                if file_key_method == "password":
                    crypt_filefolder.encrypt_file_with_password(output_file_path, file_password)
                elif file_key_method == "AES":
                    # TODO: 共通鍵暗号化ロジックを実装
                    raise NotImplementedError("共通鍵暗号化 (ファイル) は未実装です。")
                elif file_key_method == "RSA":
                    # TODO: 公開鍵暗号化ロジックを実装 (ハイブリッド方式推奨)
                    raise NotImplementedError("公開鍵暗号型 (ファイル) は未実装です。")
                elif file_key_method == "PGP":
                    # TODO: PGP公開鍵暗号化ロジックを実装 (ハイブリッド方式推奨)
                    raise NotImplementedError("PGP公開鍵暗号型 (ファイル) は未実装です。")
                elif file_key_method == "password_RSA":
                    # TODO: パスワードと公開鍵暗号化ロジックを実装
                    raise NotImplementedError("パスワードと公開鍵暗号型 (ファイル) は未実装です。")
                elif file_key_method == "password_PGP":
                    # TODO: パスワードとPGP公開鍵暗号化ロジックを実装
                    raise NotImplementedError("パスワードとPGP公開鍵暗号型 (ファイル) は未実装です。")
                elif file_key_method == "AES_RSA":
                    # TODO: 共通鍵と公開鍵暗号化ロジックを実装
                    raise NotImplementedError("共通鍵と公開鍵暗号型 (ファイル) は未実装です。")
                elif file_key_method == "AES_PGP":
                    # TODO: 共通鍵とPGP公開鍵暗号化ロジックを実装
                    raise NotImplementedError("共通鍵とPGP公開鍵暗号型 (ファイル) は未実装です。")
                log_message('info', f"ファイルを暗号化しました: {file_path} -> {output_file_path}")
            elif file_mode == 'd':
                if file_key_method == "password":
                    crypt_filefolder.encrypt_file_with_password(output_file_path, file_password)
                elif file_key_method == "AES":
                    # TODO: 共通鍵復号化ロジックを実装
                    raise NotImplementedError("共通鍵復号化 (ファイル) は未実装です。")
                elif file_key_method == "RSA":
                    # TODO: 秘密鍵復号化ロジックを実装 (ハイブリッド方式推奨)
                    raise NotImplementedError("秘密鍵復号化 (ファイル) は未実装です。")
                elif file_key_method == "PGP":
                    # TODO: PGP秘密鍵復号化ロジックを実装 (ハイブリッド方式推奨)
                    raise NotImplementedError("PGP秘密鍵復号化 (ファイル) は未実装です。")
                elif file_key_method == "password_RSA":
                    # TODO: パスワードと秘密鍵復号化ロジックを実装
                    raise NotImplementedError("パスワードと秘密鍵復号化 (ファイル) は未実装です。")
                elif file_key_method == "password_PGP":
                    # TODO: パスワードとPGP秘密鍵復号化ロジックを実装
                    raise NotImplementedError("パスワードとPGP秘密鍵復号化 (ファイル) は未実装です。")
                elif file_key_method == "AES_RSA":
                    # TODO: 共通鍵と秘密鍵復号化ロジックを実装
                    raise NotImplementedError("共通鍵と秘密鍵復号化 (ファイル) は未実装です。")
                elif file_key_method == "AES_PGP":
                    # TODO: 共通鍵とPGP秘密鍵復号化ロジックを実装
                    raise NotImplementedError("共通鍵とPGP秘密鍵復号化 (ファイル) は未実装です。")
                log_message('info', f"ファイルを復号化しました: {file_path} -> {output_file_path}")
        except Exception as e:
            log_message('error', f"ファイル {file_path} の処理に失敗しました: {e}", exc_info=True)
            raise # GUIの処理でキャッチするために再スロー

    def _process_directory(self, directory_path, file_mode, file_key_method, file_password):
        """
        ディレクトリ内の全ファイルを暗号化または復号化する。
        処理結果は新しいサブフォルダに元のディレクトリ構造を保って保存される。
        """
        if file_mode == 'e':
            output_base_dir = directory_path + appconfig.ENCRYPTED_SUFFIX
        elif file_mode == 'd':
            output_base_dir = directory_path + appconfig.DECRYPTED_SUFFIX
        else:
            raise ValueError("無効なモードです。")

        # 既存の出力ディレクトリがあれば削除し、新しいディレクトリ構造をコピー
        if os.path.exists(output_base_dir):
            shutil.rmtree(output_base_dir)
            log_message('warning', f"既存の出力ディレクトリを削除しました: {output_base_dir}")

        # 元のディレクトリ構造を維持してコピー
        shutil.copytree(directory_path, output_base_dir, dirs_exist_ok=True)
        log_message('info', f"出力ディレクトリ構造を作成しました: {output_base_dir}")

        files_to_process = fileoperations.get_files_in_directory(output_base_dir) # コピーしたディレクトリ内のファイルリストを取得

        for file in files_to_process: # type: ignore
            try:
                if file_mode == 'e':
                    if file_key_method == "password":
                        crypt_filefolder.encrypt_file_with_password(file, file_password)
                    elif file_key_method == "AES":
                        # TODO: 共通鍵暗号化ロジックを実装
                        log_message('warning', f"共通鍵暗号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "RSA":
                        # TODO: 公開鍵暗号化ロジックを実装 (ハイブリッド方式推奨)
                        log_message('warning', f"公開鍵暗号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "PGP":
                        # TODO: PGP公開鍵暗号化ロジックを実装 (ハイブリッド方式推奨)
                        log_message('warning', f"PGP公開鍵暗号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "password_RSA":
                        # TODO: パスワードと公開鍵暗号化ロジックを実装
                        log_message('warning', f"パスワードと公開鍵暗号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "password_PGP":
                        # TODO: パスワードとPGP公開鍵暗号化ロジックを実装
                        log_message('warning', f"パスワードとPGP公開鍵暗号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "AES_RSA":
                        # TODO: 共通鍵と公開鍵暗号化ロジックを実装
                        log_message('warning', f"共通鍵と公開鍵暗号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "AES_PGP":
                        # TODO: 共通鍵とPGP公開鍵暗号化ロジックを実装
                        log_message('warning', f"共通鍵とPGP公開鍵暗号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    log_message('info', f"ファイルを暗号化しました: {file}")
                elif file_mode == 'd':
                    if file_key_method == "password":
                        crypt_filefolder.decrypt_file_with_password(file, file_password)
                    elif file_key_method == "AES":
                        # TODO: 共通鍵復号化ロジックを実装
                        log_message('warning', f"共通鍵復号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "RSA":
                        # TODO: 秘密鍵復号化ロジックを実装 (ハイブリッド方式推奨)
                        log_message('warning', f"秘密鍵復号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "PGP":
                        # TODO: PGP秘密鍵復号化ロジックを実装 (ハイブリッド方式推奨)
                        log_message('warning', f"PGP秘密鍵復号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "password_RSA":
                        # TODO: パスワードと秘密鍵復号化ロジックを実装
                        log_message('warning', f"パスワードと秘密鍵復号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "password_PGP":
                        # TODO: パスワードとPGP秘密鍵復号化ロジックを実装
                        log_message('warning', f"パスワードとPGP秘密鍵復号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "AES_RSA":
                        # TODO: 共通鍵と秘密鍵復号化ロジックを実装
                        log_message('warning', f"共通鍵と秘密鍵復号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    elif file_key_method == "AES_PGP":
                        # TODO: 共通鍵とPGP秘密鍵復号化ロジックを実装
                        log_message('warning', f"共通鍵とPGP秘密鍵復号化 (ファイル) は未実装のためスキップ: {file}")
                        continue
                    log_message('info', f"ファイルを復号化しました: {file}")
            except Exception as e:
                log_message('error', f"ファイル {file} の処理中にエラーが発生しました: {e}", exc_info=True)
                notifications.show_error("処理エラー", f"ファイル '{os.path.basename(file)}' の処理中に問題が発生しました。\n{e}", parent=self)

    def _execute_text_process(self):
        """
        テキスト文章の暗号化・復号化処理を実行する。
        結果はDeepL風の出力テキストエリアに表示される。
        """
        input_text = self.text_input_content.get() # StringVarから取得
        text_mode = self.text_mode.get()
        text_key_method_display = self.text_key_method.get()
        text_password = self.text_password_input.get()

        selected_text_key_method_internal = next((v for k, v in appconfig.KEYMETHODS_DICT.items() if k == text_key_method_display), None)

        if not input_text:
            notifications.show_warning("入力エラー", "テキストを入力してください。", parent=self)
            log_message('warning', "テキスト処理: 入力テキストが空です。")
            return

        if selected_text_key_method_internal == "password" and not text_password:
            notifications.show_warning("入力エラー", "パスワードを入力してください。", parent=self)
            log_message('warning', "テキスト処理: パスワードが未入力です。")
            return

        self.status_bar.config(text="テキスト処理中...")
        log_message('info', f"テキスト処理開始: モード={text_mode}, キー方式={selected_text_key_method_internal}")

        try:
            processed_text = ""
            if text_mode == 'e':
                if selected_text_key_method_internal == "password":
                    processed_text = crypt_text.encrypt_text_with_password(input_text, text_password)
                elif selected_text_key_method_internal == "AES":
                    # TODO: 共通鍵を使ったテキスト暗号化ロジックを実装
                    raise NotImplementedError("共通鍵暗号化 (テキスト) は未実装です。")
                elif selected_text_key_method_internal == "RSA":
                    # TODO: 公開鍵を使ったテキスト暗号化ロジックを実装 (ハイブリッド方式推奨)
                    raise NotImplementedError("公開鍵暗号化 (テキスト) は未実装です。")
                elif selected_text_key_method_internal == "PGP":
                    # TODO: PGP公開鍵を使ったテキスト暗号化ロジックを実装 (ハイブリッド方式推奨)
                    raise NotImplementedError("PGP公開鍵暗号化 (テキスト) は未実装です。")
                elif selected_text_key_method_internal == "password_RSA":
                    # TODO: パスワードと公開鍵を使ったテキスト暗号化ロジックを実装
                    raise NotImplementedError("パスワードと公開鍵暗号化 (テキスト) は未実装です。")
                elif selected_text_key_method_internal == "password_PGP":
                    # TODO: パスワードとPGP公開鍵を使ったテキスト暗号化ロジックを実装
                    raise NotImplementedError("パスワードとPGP公開鍵暗号化 (テキスト) は未実装です。")
                elif selected_text_key_method_internal == "AES_RSA":
                    # TODO: 共通鍵と公開鍵を使ったテキスト暗号化ロジックを実装
                    raise NotImplementedError("共通鍵と公開鍵暗号化 (テキスト) は未実装です。")
                elif selected_text_key_method_internal == "AES_PGP":
                    # TODO: 共通鍵とPGP公開鍵を使ったテキスト暗号化ロジックを実装
                    raise NotImplementedError("共通鍵とPGP公開鍵暗号化 (テキスト) は未実装です。")
                log_message('info', "テキストが暗号化されました。")
            elif text_mode == 'd':
                if selected_text_key_method_internal == "password":
                    processed_text = crypt_text.decrypt_text_with_password(input_text, text_password)
                elif selected_text_key_method_internal == "AES":
                    # TODO: 共通鍵を使ったテキスト復号化ロジックを実装
                    raise NotImplementedError("共通鍵復号化 (テキスト) は未実装です。")
                elif selected_text_key_method_internal == "RSA":
                    # TODO: 秘密鍵を使ったテキスト復号化ロジックを実装
                    raise NotImplementedError("秘密鍵復号化 (テキスト) は未実装です。")
                elif selected_text_key_method_internal == "PGP":
                    # TODO: PGP秘密鍵を使ったテキスト復号化ロジックを実装
                    raise NotImplementedError("PGP秘密鍵復号化 (テキスト) は未実装です。")
                elif selected_text_key_method_internal == "password_RSA":
                    # TODO: パスワードと秘密鍵を使ったテキスト復号化ロジックを実装
                    raise NotImplementedError("パスワードと秘密鍵復号化 (テキスト) は未実装です。")
                elif selected_text_key_method_internal == "password_PGP":
                    # TODO: パスワードとPGP秘密鍵を使ったテキスト復号化ロジックを実装
                    raise NotImplementedError("パスワードとPGP秘密鍵復号化 (テキスト) は未実装です。")
                elif selected_text_key_method_internal == "AES_RSA":
                    # TODO: 共通鍵と秘密鍵を使ったテキスト復号化ロジックを実装
                    raise NotImplementedError("共通鍵と秘密鍵復号化 (テキスト) は未実装です。")
                elif selected_text_key_method_internal == "AES_PGP":
                    # TODO: 共通鍵とPGP秘密鍵を使ったテキスト復号化ロジックを実装
                    raise NotImplementedError("共通鍵とPGP秘密鍵復号化 (テキスト) は未実装です。")
                log_message('info', "テキストが復号化されました。")

            self._update_output_text_area(processed_text)
            self.status_bar.config(text="テキスト処理完了")
            notifications.show_info("完了", "テキストの処理が完了しました。", parent=self)

        except NotImplementedError as e:
            self.status_bar.config(text=f"エラー: {e}")
            log_message('error', f"未実装の機能が呼び出されました: {e}")
            notifications.show_error("未実装", f"このキー生成方式はまだ実装されていません。\n{e}", parent=self)
        except Exception as e:
            self.status_bar.config(text=f"エラー: {e}")
            log_message('error', f"テキスト処理中にエラーが発生しました: {e}", exc_info=True)
            notifications.show_error("エラー", f"テキストの処理中にエラーが発生しました。\n{e}", parent=self)

    def _update_output_text_area(self, text_content):
        """
        出力テキストエリアを更新する (読み取り専用)。
        """
        self.output_text_area.config(state=tk.NORMAL)
        self.output_text_area.delete(1.0, tk.END)
        self.output_text_area.insert(tk.END, text_content)
        self.output_text_area.config(state=tk.DISABLED)

    # ログ表示ウィンドウの呼び出し（必要であればメニューなどに組み込む）
    def _show_log_window(self):
        """
        ログ表示ウィンドウを開く。
        """
        loggerconfig.show_log_window()

if __name__ == "__main__":
    app = Application()
    app.mainloop()
