# <PythonApplicationRootFolder>\modules\tests\test_PythonScriptsBaseFile.py

import os
import sys
import time  # time.sleep をパッチするために追加
import tkinter as tk
import unittest
from unittest.mock import MagicMock, call, patch

# テスト対象のモジュールをインポートする前に、PROJECT_ROOT を sys.path に追加
# PyInstallerでビルドされる場合とスクリプトとして実行される場合の両方に対応し、
# アプリケーションのルートディレクトリをsys.pathに追加してモジュールをインポート可能にする。
# appconfig.py や modules フォルダがこのPROJECT_ROOT直下にあることを想定する。
if getattr(sys, 'frozen', False):
    # PyInstallerでフリーズされた場合、実行ファイルのあるディレクトリがルート
    TEST_PROJECT_ROOT = os.path.dirname(sys.executable)
else:
    # スクリプトとして実行される場合、このスクリプトのあるディレクトリがルート
    # テストファイルが modules/tests にある場合、二つ上のディレクトリがルート
    TEST_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))

if TEST_PROJECT_ROOT not in sys.path:
    sys.path.insert(0, TEST_PROJECT_ROOT)
    # print(f"Added {TEST_PROJECT_ROOT} to sys.path for module import in test.") # デバッグ用

# ここで Application をインポートする。
# これにより、PythonScriptsBaseFile がロードされ、その中で appconfig などがロードされる。
# その後で、PythonScriptsBaseFile が参照する属性をパッチする。
# OriginalApplication として保持し、テスト内で使用
from PythonScriptsBaseFile import Application as OriginalApplication


# 仮のMockAppConfigクラス（appconfigのモック用）
class MockAppConfig:
    APPNAME = "TestApp"
    APPVERSION = "0.0.1"
    APPDATA_DIRPATH = "mock/appdata"
    SETTINGS_FILEPATH = "mock/settings.json"
    DEFAULT_SETTINGS = {}
    APPAUTHOR = "Test Author" # messagebox で使用されるため追加

class TestApplicationInitialization(unittest.TestCase):

    # 各テストメソッドの前後でモックをリセットするヘルパー
    def _reset_mocks(self, *mocks):
        for m in mocks:
            if isinstance(m, MagicMock): # MagicMock の場合のみリセット
                m.reset_mock()
            # os.makedirs のように return_value がない場合は、手動で状態をリセットする必要がある場合がある
            # 今回は os.makedirs は assert_not_called() のみが重要なので、ここでは特に何もしない

    # @patch のターゲットを PythonScriptsBaseFile モジュール内の参照に指定
    # PythonScriptsBaseFile.py 内でインポートされているモジュールや関数、クラスに対してパッチを適用
    @patch('PythonScriptsBaseFile.appconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.loggerconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.settingsmanager', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.notifications', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.asynctasks', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.os.path.exists', return_value=True) # os もパッチ
    @patch('PythonScriptsBaseFile.os.makedirs') # os もパッチ
    @patch('PythonScriptsBaseFile.sys.exit') # sys もパッチ
    @patch('PythonScriptsBaseFile.tk.Tk', new_callable=MagicMock) # tk.Tk をパッチ
    @patch('PythonScriptsBaseFile.tk.Menu', new_callable=MagicMock) # tk.Menu をパッチ
    @patch('PythonScriptsBaseFile.ttk.Frame', new_callable=MagicMock) # ttk.Frame をパッチ
    @patch('PythonScriptsBaseFile.ttk.LabelFrame', new_callable=MagicMock) # ttk.LabelFrame をパッチ
    @patch('PythonScriptsBaseFile.ttk.Label', new_callable=MagicMock) # ttk.Label をパッチ
    @patch('PythonScriptsBaseFile.ttk.Entry', new_callable=MagicMock) # ttk.Entry をパッチ
    @patch('PythonScriptsBaseFile.ttk.Button', new_callable=MagicMock) # ttk.Button をパッチ
    @patch('PythonScriptsBaseFile.ScrolledText', new_callable=MagicMock) # ScrolledText をパッチ
    @patch('PythonScriptsBaseFile.messagebox', new_callable=MagicMock) # messagebox をパッチ
    @patch('time.sleep') # _perform_long_task で使用
    def test_app_initialization(self, mock_sleep, mock_messagebox, mock_ScrolledText,
                                mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                                mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                                mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                                mock_asynctasks, mock_notifications, mock_settingsmanager,
                                mock_loggerconfig, mock_appconfig):
        """アプリケーションが正しく初期化されるかテスト"""
        # 各テストメソッドの開始時にモックをリセット
        self._reset_mocks(mock_sleep, mock_messagebox, mock_ScrolledText,
                          mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                          mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                          mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                          mock_asynctasks, mock_notifications, mock_settingsmanager,
                          mock_loggerconfig, mock_appconfig)

        # モックの属性を設定
        mock_appconfig.APPNAME = MockAppConfig.APPNAME
        mock_appconfig.APPVERSION = MockAppConfig.APPVERSION
        mock_appconfig.APPDATA_DIRPATH = MockAppConfig.APPDATA_DIRPATH
        mock_appconfig.SETTINGS_FILEPATH = MockAppConfig.SETTINGS_FILEPATH
        mock_appconfig.DEFAULT_SETTINGS = MockAppConfig.DEFAULT_SETTINGS
        mock_appconfig.APPAUTHOR = MockAppConfig.APPAUTHOR

        mock_loggerconfig.log_message.return_value = None

        mock_settings_manager_instance = mock_settingsmanager.SettingsManager.return_value
        mock_settings_manager_instance.load_settings.return_value = {}
        mock_settings_manager_instance.save_settings.return_value = None # save_settings のモックも必要

        mock_tk_instance = mock_tk_Tk.return_value
        mock_tk_instance.protocol.return_value = None
        mock_tk_instance.option_add.return_value = None
        mock_tk_instance.geometry.return_value = None
        mock_tk_instance.title.return_value = None
        mock_tk_instance.config.return_value = None
        mock_tk_instance.destroy.return_value = None

        mock_ScrolledText_instance = mock_ScrolledText.return_value
        mock_ScrolledText_instance.config.return_value = None
        mock_ScrolledText_instance.insert.return_value = None
        mock_ScrolledText_instance.see.return_value = None

        # `tk.SUNKEN` のような定数はパッチされないので、元の値を参照できるようにしておく
        # PythonScriptsBaseFile.py では `tk.SUNKEN` と直接書かれているため、
        # `tk` モジュールをパッチした場合、そのモックインスタンスの属性として `SUNKEN` を設定する必要がある。
        # 正しいパスは PythonScriptsBaseFile.tk.SUNKEN
        mock_tk_Tk.SUNKEN = tk.SUNKEN 

        # Application のインスタンス化を実行
        app = OriginalApplication()

        # Tk() が呼ばれたことを確認 (Application の super().__init__() 経由)
        mock_tk_Tk.assert_called_once()
        
        # title が設定されたことを確認
        mock_tk_instance.title.assert_called_once_with(f"{MockAppConfig.APPNAME} - {MockAppConfig.APPVERSION}")
        
        # protocol が設定されたことを確認
        mock_tk_instance.protocol.assert_called_once_with("WM_DELETE_WINDOW", app._on_closing)

        # 各ウィジェットのコンストラクタが呼ばれたことを確認
        mock_ttk_Frame.assert_called_once() # メインフレーム
        self.assertGreaterEqual(mock_ttk_LabelFrame.call_count, 1) # 複数回呼ばれる可能性あり
        self.assertGreaterEqual(mock_ttk_Label.call_count, 1)      # 複数回呼ばれる可能性あり
        mock_ttk_Entry.assert_called_once()
        mock_ttk_Button.assert_called_once()
        mock_ScrolledText.assert_called_once()
        self.assertGreaterEqual(mock_tk_Menu.call_count, 1)       # 複数回呼ばれる可能性あり

        # settingsmanager.SettingsManager のインスタンスが作成され、load_settings が呼ばれたことを確認
        mock_settingsmanager.SettingsManager.assert_called_once_with(
            MockAppConfig.SETTINGS_FILEPATH,
            MockAppConfig.DEFAULT_SETTINGS,
            mock_loggerconfig.log_message
        )
        mock_settings_manager_instance.load_settings.assert_called_once()

        # os.makedirs が呼ばれていないことを確認 (os.path.exists が True のため)
        mock_os_makedirs.assert_not_called()

        # sys.exit が呼ばれていないことを確認
        mock_sys_exit.assert_not_called()
        
        # ログメッセージが正しく出力されたことを確認 (オプション)
        mock_loggerconfig.log_message.assert_any_call('info', "アプリケーションが開始されました。")
        # PROJECT_ROOT は動的に決定されるため、正確なパスの比較は難しい場合があります。
        # mock_loggerconfig.log_message.assert_any_call('info', f"プロジェクトルート: {os.path.dirname(os.path.abspath(__file__))}") 
        mock_loggerconfig.log_message.assert_any_call('info', "アプリケーションのGUIが初期化されました。")


    @patch('PythonScriptsBaseFile.appconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.loggerconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.settingsmanager', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.notifications', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.asynctasks', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.os.path.exists', return_value=True)
    @patch('PythonScriptsBaseFile.os.makedirs')
    @patch('PythonScriptsBaseFile.sys.exit')
    @patch('PythonScriptsBaseFile.tk.Tk', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.tk.Menu', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Frame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.LabelFrame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Label', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Entry', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Button', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ScrolledText', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.messagebox', new_callable=MagicMock)
    @patch('time.sleep')
    def test_update_log_text_area(self, mock_sleep, mock_messagebox, mock_ScrolledText,
                                mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                                mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                                mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                                mock_asynctasks, mock_notifications, mock_settingsmanager,
                                mock_loggerconfig, mock_appconfig):
        """ログ表示エリア更新処理をテスト"""
        self._reset_mocks(mock_sleep, mock_messagebox, mock_ScrolledText,
                          mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                          mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                          mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                          mock_asynctasks, mock_notifications, mock_settingsmanager,
                          mock_loggerconfig, mock_appconfig)

        mock_appconfig.APPNAME = MockAppConfig.APPNAME
        mock_appconfig.APPVERSION = MockAppConfig.APPVERSION
        mock_appconfig.APPDATA_DIRPATH = MockAppConfig.APPDATA_DIRPATH
        mock_appconfig.SETTINGS_FILEPATH = MockAppConfig.SETTINGS_FILEPATH
        mock_appconfig.DEFAULT_SETTINGS = MockAppConfig.DEFAULT_SETTINGS
        mock_appconfig.APPAUTHOR = MockAppConfig.APPAUTHOR

        mock_loggerconfig.log_message.return_value = None

        mock_settings_manager_instance = mock_settingsmanager.SettingsManager.return_value
        mock_settings_manager_instance.load_settings.return_value = {}
        mock_settings_manager_instance.save_settings.return_value = None

        mock_tk_instance = mock_tk_Tk.return_value
        mock_tk_instance.protocol.return_value = None
        mock_tk_instance.option_add.return_value = None
        mock_tk_instance.geometry.return_value = None
        mock_tk_instance.title.return_value = None
        mock_tk_instance.config.return_value = None
        mock_tk_instance.destroy.return_value = None

        mock_ScrolledText_instance = mock_ScrolledText.return_value
        mock_ScrolledText_instance.config.return_value = None
        mock_ScrolledText_instance.insert.return_value = None
        mock_ScrolledText_instance.see.return_value = None

        mock_tk_Tk.SUNKEN = tk.SUNKEN

        app = OriginalApplication()

        self.assertIs(app.log_text_area, mock_ScrolledText_instance,
                      f"app.log_text_area ({app.log_text_area}) is not MockScrolledText.return_value ({mock_ScrolledText_instance})")

        test_message = "Test log message"
        app._update_log_text_area(test_message)

        mock_ScrolledText_instance.config.assert_has_calls([
            call(state=tk.NORMAL),
            call(state=tk.DISABLED)
        ])
        mock_ScrolledText_instance.insert.assert_called_once_with(tk.END, test_message + "\n")
        mock_ScrolledText_instance.see.assert_called_once_with(tk.END)

    @patch('PythonScriptsBaseFile.appconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.loggerconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.settingsmanager', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.notifications', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.asynctasks', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.os.path.exists', return_value=True)
    @patch('PythonScriptsBaseFile.os.makedirs')
    @patch('PythonScriptsBaseFile.sys.exit')
    @patch('PythonScriptsBaseFile.tk.Tk', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.tk.Menu', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Frame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.LabelFrame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Label', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Entry', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Button', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ScrolledText', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.messagebox', new_callable=MagicMock)
    @patch('time.sleep')
    def test_on_closing_saves_settings(self, mock_sleep, mock_messagebox, mock_ScrolledText,
                                mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                                mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                                mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                                mock_asynctasks, mock_notifications, mock_settingsmanager,
                                mock_loggerconfig, mock_appconfig):
        """ウィンドウが閉じられるときに設定が保存されるかテスト"""
        self._reset_mocks(mock_sleep, mock_messagebox, mock_ScrolledText,
                          mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                          mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                          mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                          mock_asynctasks, mock_notifications, mock_settingsmanager,
                          mock_loggerconfig, mock_appconfig)

        mock_appconfig.APPNAME = MockAppConfig.APPNAME
        mock_appconfig.APPVERSION = MockAppConfig.APPVERSION
        mock_appconfig.APPDATA_DIRPATH = MockAppConfig.APPDATA_DIRPATH
        mock_appconfig.SETTINGS_FILEPATH = MockAppConfig.SETTINGS_FILEPATH
        mock_appconfig.DEFAULT_SETTINGS = MockAppConfig.DEFAULT_SETTINGS
        mock_appconfig.APPAUTHOR = MockAppConfig.APPAUTHOR

        mock_loggerconfig.log_message.return_value = None

        mock_settings_manager_instance = mock_settingsmanager.SettingsManager.return_value
        mock_settings_manager_instance.load_settings.return_value = {}
        mock_settings_manager_instance.save_settings.return_value = None

        mock_tk_instance = mock_tk_Tk.return_value
        mock_tk_instance.protocol.return_value = None
        mock_tk_instance.option_add.return_value = None
        mock_tk_instance.geometry.return_value = None
        mock_tk_instance.title.return_value = None
        mock_tk_instance.config.return_value = None
        mock_tk_instance.destroy.return_value = None

        mock_ScrolledText_instance = mock_ScrolledText.return_value
        mock_ScrolledText_instance.config.return_value = None
        mock_ScrolledText_instance.insert.return_value = None
        mock_ScrolledText_instance.see.return_value = None

        mock_tk_Tk.SUNKEN = tk.SUNKEN

        app = OriginalApplication()
        app._on_closing()
        mock_settings_manager_instance.save_settings.assert_called_once_with(app.settings)
        mock_tk_instance.destroy.assert_called_once()
        mock_loggerconfig.log_message.assert_any_call('info', "アプリケーションを終了します。設定を保存しました。")

    @patch('PythonScriptsBaseFile.appconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.loggerconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.settingsmanager', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.notifications', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.asynctasks', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.os.path.exists', return_value=True)
    @patch('PythonScriptsBaseFile.os.makedirs')
    @patch('PythonScriptsBaseFile.sys.exit')
    @patch('PythonScriptsBaseFile.tk.Tk', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.tk.Menu', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Frame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.LabelFrame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Label', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Entry', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Button', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ScrolledText', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.messagebox', new_callable=MagicMock)
    @patch('time.sleep')
    def test_on_execute_button_click_no_input(self, mock_sleep, mock_messagebox, mock_ScrolledText,
                                mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                                mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                                mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                                mock_asynctasks, mock_notifications, mock_settingsmanager,
                                mock_loggerconfig, mock_appconfig):
        """実行ボタンクリック時に入力がない場合の警告表示をテスト"""
        self._reset_mocks(mock_sleep, mock_messagebox, mock_ScrolledText,
                          mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                          mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                          mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                          mock_asynctasks, mock_notifications, mock_settingsmanager,
                          mock_loggerconfig, mock_appconfig)

        mock_appconfig.APPNAME = MockAppConfig.APPNAME
        mock_appconfig.APPVERSION = MockAppConfig.APPVERSION
        mock_appconfig.APPDATA_DIRPATH = MockAppConfig.APPDATA_DIRPATH
        mock_appconfig.SETTINGS_FILEPATH = MockAppConfig.SETTINGS_FILEPATH
        mock_appconfig.DEFAULT_SETTINGS = MockAppConfig.DEFAULT_SETTINGS
        mock_appconfig.APPAUTHOR = MockAppConfig.APPAUTHOR

        mock_loggerconfig.log_message.return_value = None

        mock_settings_manager_instance = mock_settingsmanager.SettingsManager.return_value
        mock_settings_manager_instance.load_settings.return_value = {}
        mock_settings_manager_instance.save_settings.return_value = None

        mock_tk_instance = mock_tk_Tk.return_value
        mock_tk_instance.protocol.return_value = None
        mock_tk_instance.option_add.return_value = None
        mock_tk_instance.geometry.return_value = None
        mock_tk_instance.title.return_value = None
        mock_tk_instance.config.return_value = None
        mock_tk_instance.destroy.return_value = None

        mock_ScrolledText_instance = mock_ScrolledText.return_value
        mock_ScrolledText_instance.config.return_value = None
        mock_ScrolledText_instance.insert.return_value = None
        mock_ScrolledText_instance.see.return_value = None

        mock_tk_Tk.SUNKEN = tk.SUNKEN

        app = OriginalApplication()
        app.some_input_var.set("") # 入力を空に設定
        app._on_execute_button_click()
        mock_notifications.show_warning.assert_called_once_with("入力エラー", "何か入力してください。", parent=app)
        mock_loggerconfig.log_message.assert_any_call('warning', "実行ボタン: 入力値が空です。")
        mock_settings_manager_instance.save_settings.assert_not_called() # 処理が進まないので設定は保存されない

    @patch('PythonScriptsBaseFile.appconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.loggerconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.settingsmanager', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.notifications', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.asynctasks', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.os.path.exists', return_value=True)
    @patch('PythonScriptsBaseFile.os.makedirs')
    @patch('PythonScriptsBaseFile.sys.exit')
    @patch('PythonScriptsBaseFile.tk.Tk', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.tk.Menu', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Frame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.LabelFrame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Label', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Entry', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Button', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ScrolledText', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.messagebox', new_callable=MagicMock)
    @patch('time.sleep')
    def test_on_execute_button_click_with_input(self, mock_sleep, mock_messagebox, mock_ScrolledText,
                                mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                                mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                                mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                                mock_asynctasks, mock_notifications, mock_settingsmanager,
                                mock_loggerconfig, mock_appconfig):
        """実行ボタンクリック時に入力がある場合の非同期タスク開始をテスト"""
        self._reset_mocks(mock_sleep, mock_messagebox, mock_ScrolledText,
                          mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                          mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                          mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                          mock_asynctasks, mock_notifications, mock_settingsmanager,
                          mock_loggerconfig, mock_appconfig)

        mock_appconfig.APPNAME = MockAppConfig.APPNAME
        mock_appconfig.APPVERSION = MockAppConfig.APPVERSION
        mock_appconfig.APPDATA_DIRPATH = MockAppConfig.APPDATA_DIRPATH
        mock_appconfig.SETTINGS_FILEPATH = MockAppConfig.SETTINGS_FILEPATH
        mock_appconfig.DEFAULT_SETTINGS = MockAppConfig.DEFAULT_SETTINGS
        mock_appconfig.APPAUTHOR = MockAppConfig.APPAUTHOR

        mock_loggerconfig.log_message.return_value = None

        mock_settings_manager_instance = mock_settingsmanager.SettingsManager.return_value
        mock_settings_manager_instance.load_settings.return_value = {}
        mock_settings_manager_instance.save_settings.return_value = None

        mock_tk_instance = mock_tk_Tk.return_value
        mock_tk_instance.protocol.return_value = None
        mock_tk_instance.option_add.return_value = None
        mock_tk_instance.geometry.return_value = None
        mock_tk_instance.title.return_value = None
        mock_tk_instance.config.return_value = None
        mock_tk_instance.destroy.return_value = None

        mock_ScrolledText_instance = mock_ScrolledText.return_value
        mock_ScrolledText_instance.config.return_value = None
        mock_ScrolledText_instance.insert.return_value = None
        mock_ScrolledText_instance.see.return_value = None

        mock_tk_Tk.SUNKEN = tk.SUNKEN

        app = OriginalApplication()
        test_input = "test_value"
        app.some_input_var.set(test_input)
        app._on_execute_button_click()

        self.assertEqual(app.current_status_message.get(), "処理中...")
        mock_loggerconfig.log_message.assert_any_call('info', f"実行処理を開始します。入力値: '{test_input}'")

        mock_asynctasks.run_async_task.assert_called_once_with(
            app,
            app._perform_long_task,
            app._on_task_complete,
            error_callback=app._on_task_error,
            data_to_process=test_input
        )
        # notifications.show_info は非同期タスク完了時に呼ばれるので、ここでは呼ばれない
        mock_notifications.show_info.assert_not_called()

    @patch('PythonScriptsBaseFile.appconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.loggerconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.settingsmanager', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.notifications', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.asynctasks', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.os.path.exists', return_value=True)
    @patch('PythonScriptsBaseFile.os.makedirs')
    @patch('PythonScriptsBaseFile.sys.exit')
    @patch('PythonScriptsBaseFile.tk.Tk', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.tk.Menu', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Frame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.LabelFrame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Label', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Entry', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Button', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ScrolledText', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.messagebox', new_callable=MagicMock)
    @patch('time.sleep')
    def test_perform_long_task(self, mock_sleep, mock_messagebox, mock_ScrolledText,
                                mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                                mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                                mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                                mock_asynctasks, mock_notifications, mock_settingsmanager,
                                mock_loggerconfig, mock_appconfig):
        """長時間タスク処理をテスト"""
        self._reset_mocks(mock_sleep, mock_messagebox, mock_ScrolledText,
                          mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                          mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                          mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                          mock_asynctasks, mock_notifications, mock_settingsmanager,
                          mock_loggerconfig, mock_appconfig)

        mock_appconfig.APPNAME = MockAppConfig.APPNAME
        mock_appconfig.APPVERSION = MockAppConfig.APPVERSION
        mock_appconfig.APPDATA_DIRPATH = MockAppConfig.APPDATA_DIRPATH
        mock_appconfig.SETTINGS_FILEPATH = MockAppConfig.SETTINGS_FILEPATH
        mock_appconfig.DEFAULT_SETTINGS = MockAppConfig.DEFAULT_SETTINGS
        mock_appconfig.APPAUTHOR = MockAppConfig.APPAUTHOR

        mock_loggerconfig.log_message.return_value = None

        mock_settings_manager_instance = mock_settingsmanager.SettingsManager.return_value
        mock_settings_manager_instance.load_settings.return_value = {}
        mock_settings_manager_instance.save_settings.return_value = None

        mock_tk_instance = mock_tk_Tk.return_value
        mock_tk_instance.protocol.return_value = None
        mock_tk_instance.option_add.return_value = None
        mock_tk_instance.geometry.return_value = None
        mock_tk_instance.title.return_value = None
        mock_tk_instance.config.return_value = None
        mock_tk_instance.destroy.return_value = None

        mock_ScrolledText_instance = mock_ScrolledText.return_value
        mock_ScrolledText_instance.config.return_value = None
        mock_ScrolledText_instance.insert.return_value = None
        mock_ScrolledText_instance.see.return_value = None

        mock_tk_Tk.SUNKEN = tk.SUNKEN

        app = OriginalApplication()
        test_data = "some_data"
        
        mock_sleep.return_value = None # time.sleep の戻り値設定
        result = app._perform_long_task(test_data)
        mock_sleep.assert_called_once_with(3)
        self.assertEqual(result, "処理済み: SOME_DATA")
        mock_loggerconfig.log_message.assert_any_call('info', f"長時間タスク開始: {test_data}")
        mock_loggerconfig.log_message.assert_any_call('info', f"長時間タスク完了: {result}")

    @patch('PythonScriptsBaseFile.appconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.loggerconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.settingsmanager', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.notifications', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.asynctasks', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.os.path.exists', return_value=True)
    @patch('PythonScriptsBaseFile.os.makedirs')
    @patch('PythonScriptsBaseFile.sys.exit')
    @patch('PythonScriptsBaseFile.tk.Tk', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.tk.Menu', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Frame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.LabelFrame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Label', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Entry', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Button', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ScrolledText', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.messagebox', new_callable=MagicMock)
    @patch('time.sleep')
    def test_on_task_complete(self, mock_sleep, mock_messagebox, mock_ScrolledText,
                                mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                                mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                                mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                                mock_asynctasks, mock_notifications, mock_settingsmanager,
                                mock_loggerconfig, mock_appconfig):
        """非同期タスク完了時のコールバックをテスト"""
        self._reset_mocks(mock_sleep, mock_messagebox, mock_ScrolledText,
                          mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                          mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                          mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                          mock_asynctasks, mock_notifications, mock_settingsmanager,
                          mock_loggerconfig, mock_appconfig)

        mock_appconfig.APPNAME = MockAppConfig.APPNAME
        mock_appconfig.APPVERSION = MockAppConfig.APPVERSION
        mock_appconfig.APPDATA_DIRPATH = MockAppConfig.APPDATA_DIRPATH
        mock_appconfig.SETTINGS_FILEPATH = MockAppConfig.SETTINGS_FILEPATH
        mock_appconfig.DEFAULT_SETTINGS = MockAppConfig.DEFAULT_SETTINGS
        mock_appconfig.APPAUTHOR = MockAppConfig.APPAUTHOR

        mock_loggerconfig.log_message.return_value = None

        mock_settings_manager_instance = mock_settingsmanager.SettingsManager.return_value
        mock_settings_manager_instance.load_settings.return_value = {}
        mock_settings_manager_instance.save_settings.return_value = None

        mock_tk_instance = mock_tk_Tk.return_value
        mock_tk_instance.protocol.return_value = None
        mock_tk_instance.option_add.return_value = None
        mock_tk_instance.geometry.return_value = None
        mock_tk_instance.title.return_value = None
        mock_tk_instance.config.return_value = None
        mock_tk_instance.destroy.return_value = None

        mock_ScrolledText_instance = mock_ScrolledText.return_value
        mock_ScrolledText_instance.config.return_value = None
        mock_ScrolledText_instance.insert.return_value = None
        mock_ScrolledText_instance.see.return_value = None

        mock_tk_Tk.SUNKEN = tk.SUNKEN

        app = OriginalApplication()
        test_result = "処理完了メッセージ"
        app._on_task_complete(test_result)
        self.assertEqual(app.current_status_message.get(), f"タスク完了: {test_result}")
        mock_notifications.show_info.assert_called_once_with("タスク完了", f"処理が正常に完了しました。\n結果: {test_result}", parent=app)

    @patch('PythonScriptsBaseFile.appconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.loggerconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.settingsmanager', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.notifications', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.asynctasks', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.os.path.exists', return_value=True)
    @patch('PythonScriptsBaseFile.os.makedirs')
    @patch('PythonScriptsBaseFile.sys.exit')
    @patch('PythonScriptsBaseFile.tk.Tk', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.tk.Menu', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Frame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.LabelFrame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Label', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Entry', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Button', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ScrolledText', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.messagebox', new_callable=MagicMock)
    @patch('time.sleep')
    def test_on_task_error(self, mock_sleep, mock_messagebox, mock_ScrolledText,
                                mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                                mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                                mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                                mock_asynctasks, mock_notifications, mock_settingsmanager,
                                mock_loggerconfig, mock_appconfig):
        """非同期タスクエラー時のコールバックをテスト"""
        self._reset_mocks(mock_sleep, mock_messagebox, mock_ScrolledText,
                          mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                          mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                          mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                          mock_asynctasks, mock_notifications, mock_settingsmanager,
                          mock_loggerconfig, mock_appconfig)

        mock_appconfig.APPNAME = MockAppConfig.APPNAME
        mock_appconfig.APPVERSION = MockAppConfig.APPVERSION
        mock_appconfig.APPDATA_DIRPATH = MockAppConfig.APPDATA_DIRPATH
        mock_appconfig.SETTINGS_FILEPATH = MockAppConfig.SETTINGS_FILEPATH
        mock_appconfig.DEFAULT_SETTINGS = MockAppConfig.DEFAULT_SETTINGS
        mock_appconfig.APPAUTHOR = MockAppConfig.APPAUTHOR

        mock_loggerconfig.log_message.return_value = None

        mock_settings_manager_instance = mock_settingsmanager.SettingsManager.return_value
        mock_settings_manager_instance.load_settings.return_value = {}
        mock_settings_manager_instance.save_settings.return_value = None

        mock_tk_instance = mock_tk_Tk.return_value
        mock_tk_instance.protocol.return_value = None
        mock_tk_instance.option_add.return_value = None
        mock_tk_instance.geometry.return_value = None
        mock_tk_instance.title.return_value = None
        mock_tk_instance.config.return_value = None
        mock_tk_instance.destroy.return_value = None

        mock_ScrolledText_instance = mock_ScrolledText.return_value
        mock_ScrolledText_instance.config.return_value = None
        mock_ScrolledText_instance.insert.return_value = None
        mock_ScrolledText_instance.see.return_value = None

        mock_tk_Tk.SUNKEN = tk.SUNKEN

        app = OriginalApplication()
        test_error = "エラーメッセージ"
        app._on_task_error(test_error)
        self.assertEqual(app.current_status_message.get(), f"タスクエラー: {test_error}")
        mock_notifications.show_error.assert_called_once_with("タスクエラー", f"処理中にエラーが発生しました。\n{test_error}", parent=app)
        mock_loggerconfig.log_message.assert_any_call('error', f"非同期タスクでエラーが発生しました: {test_error}", exc_info=True)
        
    @patch('PythonScriptsBaseFile.appconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.loggerconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.settingsmanager', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.notifications', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.asynctasks', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.os.path.exists', return_value=True)
    @patch('PythonScriptsBaseFile.os.makedirs')
    @patch('PythonScriptsBaseFile.sys.exit')
    @patch('PythonScriptsBaseFile.tk.Tk', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.tk.Menu', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Frame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.LabelFrame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Label', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Entry', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Button', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ScrolledText', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.messagebox', new_callable=MagicMock)
    @patch('time.sleep')
    def test_open_settings(self, mock_sleep, mock_messagebox, mock_ScrolledText,
                                mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                                mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                                mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                                mock_asynctasks, mock_notifications, mock_settingsmanager,
                                mock_loggerconfig, mock_appconfig):
        """設定ダイアログを開く処理をテスト"""
        self._reset_mocks(mock_sleep, mock_messagebox, mock_ScrolledText,
                          mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                          mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                          mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                          mock_asynctasks, mock_notifications, mock_settingsmanager,
                          mock_loggerconfig, mock_appconfig)

        mock_appconfig.APPNAME = MockAppConfig.APPNAME
        mock_appconfig.APPVERSION = MockAppConfig.APPVERSION
        mock_appconfig.APPDATA_DIRPATH = MockAppConfig.APPDATA_DIRPATH
        mock_appconfig.SETTINGS_FILEPATH = MockAppConfig.SETTINGS_FILEPATH
        mock_appconfig.DEFAULT_SETTINGS = MockAppConfig.DEFAULT_SETTINGS
        mock_appconfig.APPAUTHOR = MockAppConfig.APPAUTHOR

        mock_loggerconfig.log_message.return_value = None

        mock_settings_manager_instance = mock_settingsmanager.SettingsManager.return_value
        mock_settings_manager_instance.load_settings.return_value = {}
        mock_settings_manager_instance.save_settings.return_value = None

        mock_tk_instance = mock_tk_Tk.return_value
        mock_tk_instance.protocol.return_value = None
        mock_tk_instance.option_add.return_value = None
        mock_tk_instance.geometry.return_value = None
        mock_tk_instance.title.return_value = None
        mock_tk_instance.config.return_value = None
        mock_tk_instance.destroy.return_value = None

        mock_ScrolledText_instance = mock_ScrolledText.return_value
        mock_ScrolledText_instance.config.return_value = None
        mock_ScrolledText_instance.insert.return_value = None
        mock_ScrolledText_instance.see.return_value = None

        mock_tk_Tk.SUNKEN = tk.SUNKEN

        app = OriginalApplication()
        app._open_settings()
        mock_notifications.show_info.assert_called_once_with("設定", "設定画面を開くための機能をここに実装します。", parent=app)
        mock_loggerconfig.log_message.assert_any_call('info', "設定画面の要求がありました。")

    @patch('PythonScriptsBaseFile.appconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.loggerconfig', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.settingsmanager', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.notifications', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.modules.asynctasks', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.os.path.exists', return_value=True)
    @patch('PythonScriptsBaseFile.os.makedirs')
    @patch('PythonScriptsBaseFile.sys.exit')
    @patch('PythonScriptsBaseFile.tk.Tk', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.tk.Menu', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Frame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.LabelFrame', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Label', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Entry', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ttk.Button', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.ScrolledText', new_callable=MagicMock)
    @patch('PythonScriptsBaseFile.messagebox', new_callable=MagicMock)
    @patch('time.sleep')
    def test_show_about_dialog(self, mock_sleep, mock_messagebox, mock_ScrolledText,
                                mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                                mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                                mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                                mock_asynctasks, mock_notifications, mock_settingsmanager,
                                mock_loggerconfig, mock_appconfig):
        """バージョン情報ダイアログを表示する処理をテスト"""
        self._reset_mocks(mock_sleep, mock_messagebox, mock_ScrolledText,
                          mock_ttk_Button, mock_ttk_Entry, mock_ttk_Label,
                          mock_ttk_LabelFrame, mock_ttk_Frame, mock_tk_Menu, mock_tk_Tk,
                          mock_sys_exit, mock_os_makedirs, mock_os_path_exists,
                          mock_asynctasks, mock_notifications, mock_settingsmanager,
                          mock_loggerconfig, mock_appconfig)

        mock_appconfig.APPNAME = MockAppConfig.APPNAME
        mock_appconfig.APPVERSION = MockAppConfig.APPVERSION
        mock_appconfig.APPDATA_DIRPATH = MockAppConfig.APPDATA_DIRPATH
        mock_appconfig.SETTINGS_FILEPATH = MockAppConfig.SETTINGS_FILEPATH
        mock_appconfig.DEFAULT_SETTINGS = MockAppConfig.DEFAULT_SETTINGS
        mock_appconfig.APPAUTHOR = MockAppConfig.APPAUTHOR

        mock_loggerconfig.log_message.return_value = None

        mock_settings_manager_instance = mock_settingsmanager.SettingsManager.return_value
        mock_settings_manager_instance.load_settings.return_value = {}
        mock_settings_manager_instance.save_settings.return_value = None

        mock_tk_instance = mock_tk_Tk.return_value
        mock_tk_instance.protocol.return_value = None
        mock_tk_instance.option_add.return_value = None
        mock_tk_instance.geometry.return_value = None
        mock_tk_instance.title.return_value = None
        mock_tk_instance.config.return_value = None
        mock_tk_instance.destroy.return_value = None

        mock_ScrolledText_instance = mock_ScrolledText.return_value
        mock_ScrolledText_instance.config.return_value = None
        mock_ScrolledText_instance.insert.return_value = None
        mock_ScrolledText_instance.see.return_value = None

        mock_tk_Tk.SUNKEN = tk.SUNKEN

        app = OriginalApplication()
        app._show_about_dialog()
        mock_messagebox.showinfo.assert_called_once_with(
            "バージョン情報",
            f"{MockAppConfig.APPNAME} v{MockAppConfig.APPVERSION}\n"
            f"開発者: {MockAppConfig.APPAUTHOR}\n"
            "\n"
            "このアプリケーションは、汎用的なPythonアプリケーションの下地として提供されます。\n"
            "ご意見・ご要望は開発者までご連絡ください。",
            parent=app
        )
        mock_loggerconfig.log_message.assert_any_call('info', "バージョン情報が表示されました。")