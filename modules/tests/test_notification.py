# pythonapplicationbase\modules\tests\test_notifications.py

import os
import sys
import tkinter as tk
from tkinter import messagebox, simpledialog
from unittest.mock import MagicMock, call, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールをインポート
from modules import logmessages, notifications


# logmessages._get_logmessages_log_handling をモックするフィクスチャ
@pytest.fixture(autouse=True)
def mock_logger_config():
    """logmessages._get_logmessages_log_handling をモックするフィクスチャ"""
    with patch('modules.logmessages._get_logmessages_log_handling') as mock_get_log_handling_func:
        mock_log_message = MagicMock()
        mock_get_log_handling_func.return_value = mock_log_message
        yield mock_log_message

@pytest.fixture
def mock_tk_root():
    """テスト用のTkinterルートウィンドウを作成し、テスト後に破棄するフィクスチャ"""
    root = tk.Tk()
    root.withdraw() # ウィンドウを非表示にする
    # Tk.wait_window もモックする
    with patch.object(root, 'wait_window') as mock_wait_window:
        yield root
    root.destroy()

# --- テストケース ---

@patch.object(messagebox, 'showinfo')
def test_show_info(mock_showinfo, mock_logger_config, mock_tk_root):
    """show_infoが正しく呼び出されるかテスト"""
    notifications.show_info("Title", "Message", parent=mock_tk_root)
    mock_showinfo.assert_called_once_with("Title", "Message", parent=mock_tk_root)
    mock_logger_config.assert_called_once_with('info', "GUI情報メッセージ: Title - Message")

@patch.object(messagebox, 'showwarning')
def test_show_warning(mock_showwarning, mock_logger_config, mock_tk_root):
    """show_warningが正しく呼び出されるかテスト"""
    notifications.show_warning("Title", "Warning", parent=mock_tk_root)
    mock_showwarning.assert_called_once_with("Title", "Warning", parent=mock_tk_root)
    mock_logger_config.assert_called_once_with('warning', "GUI警告メッセージ: Title - Warning")

@patch.object(messagebox, 'showerror')
def test_show_error(mock_showerror, mock_logger_config, mock_tk_root):
    """show_errorが正しく呼び出されるかテスト"""
    notifications.show_error("Title", "Error", parent=mock_tk_root)
    mock_showerror.assert_called_once_with("Title", "Error", parent=mock_tk_root)
    mock_logger_config.assert_called_once_with('error', "GUIエラーメッセージ: Title - Error")

@patch.object(messagebox, 'askyesno', return_value=True)
def test_ask_yes_no_yes(mock_askyesno, mock_logger_config, mock_tk_root):
    """ask_yes_noで「はい」が選択された場合にTrueを返すかテスト"""
    result = notifications.ask_yes_no("Title", "Question", parent=mock_tk_root)
    mock_askyesno.assert_called_once_with("Title", "Question", parent=mock_tk_root)
    assert result is True
    # 修正: ログメッセージは `notifications.py` の実際のメッセージと一致させる
    mock_logger_config.assert_called_once_with('info', f"GUI Yes/No確認ダイアログ: Title - Question -> Result: {True}")

@patch.object(messagebox, 'askyesno', return_value=False)
def test_ask_yes_no_no(mock_askyesno, mock_logger_config, mock_tk_root):
    """ask_yes_noで「いいえ」が選択された場合にFalseを返すかテスト"""
    result = notifications.ask_yes_no("Title", "Question", parent=mock_tk_root)
    mock_askyesno.assert_called_once_with("Title", "Question", parent=mock_tk_root)
    assert result is False
    # 修正: ログメッセージは `notifications.py` の実際のメッセージと一致させる
    mock_logger_config.assert_called_once_with('info', f"GUI Yes/No確認ダイアログ: Title - Question -> Result: {False}")

@patch.object(simpledialog, 'askstring', return_value="user_input")
def test_ask_string_input_provided(mock_askstring, mock_logger_config, mock_tk_root):
    """ask_stringで入力が提供された場合に文字列を返すかテスト"""
    result = notifications.ask_string("Title", "Prompt", initialvalue="Default", show='*', parent=mock_tk_root)
    mock_askstring.assert_called_once_with("Title", "Prompt", initialvalue="Default", show='*', parent=mock_tk_root)
    assert result == "user_input"
    # 修正: ログメッセージは `notifications.py` の実際のメッセージと一致させる
    # 'Prompt: ' が入る
    mock_logger_config.assert_called_once_with('info', f"GUI文字列入力ダイアログ: Title - Prompt: Prompt -> Input: {'*' * len('user_input')}")

@patch.object(simpledialog, 'askstring', return_value=None)
def test_ask_string_input_cancelled(mock_askstring, mock_logger_config, mock_tk_root):
    """ask_stringでキャンセルされた場合にNoneを返すかテスト"""
    result = notifications.ask_string("Title", "Prompt", parent=mock_tk_root)
    mock_askstring.assert_called_once_with("Title", "Prompt", initialvalue=None, show='*', parent=mock_tk_root)
    assert result is None
    # 修正: ログメッセージは `notifications.py` の実際のメッセージと一致させる
    # 'Prompt: ' が入る
    mock_logger_config.assert_called_once_with('info', "GUI文字列入力ダイアログ: Title - Prompt: Prompt -> Input: None")


# --- show_file_selection_dialog のテスト改善 ---

# @patchデコレータは下から順にテスト関数の引数に割り当てられるため、順序を入れ替える
@patch.object(messagebox, 'showwarning') # show_warning のモックを一番下に持ってくる
@patch('tkinter.StringVar')
@patch('tkinter.Frame')
@patch('tkinter.Label')
@patch('tkinter.Button')
@patch('tkinter.Scrollbar')
@patch('tkinter.Listbox')
@patch('tkinter.Toplevel')
def test_show_file_selection_dialog_selects_file(
    MockToplevel, MockListbox, MockScrollbar, MockButton, MockLabel, MockFrame, MockStringVar,
    mock_messagebox_showwarning, # これが一番最初の@patchに対応する引数になる
    mock_logger_config, mock_tk_root
):
    """ファイル選択ダイアログでファイルが選択されるかテスト"""
    # モックインスタンスのセットアップ
    mock_toplevel_instance = MockToplevel.return_value
    mock_listbox_instance = MockListbox.return_value
    mock_string_var_instance = MockStringVar.return_value

    options = [
        ("File A", "/path/to/fileA.txt"),
        ("File B", "/path/to/fileB.log"),
    ]

    # Listboxの選択イベントをシミュレート
    mock_listbox_instance.curselection.return_value = (0,) # 最初のアイテムが選択されたとシミュレート

    # selected_path StringVar の get メソッドが期待する値を返すように設定
    # setが呼ばれると内部の状態が変化するように、getのreturn_valueも設定する
    mock_string_var_instance.get.return_value = options[0][1] # <-- この行を追加

    # Button のコマンドを捕捉するためのヘルパー
    button_commands = {}
    def mock_button_init(master, **kwargs):
        if 'command' in kwargs:
            button_commands[kwargs['text']] = kwargs['command']
        return MagicMock(_w=MagicMock())

    with patch('tkinter.Button', side_effect=mock_button_init):
        # show_file_selection_dialog を呼び出す
        # wait_window が呼ばれるまでテストは一時停止しない
        # そのため、コマンドを直接実行する
        result = notifications.show_file_selection_dialog(mock_tk_root, "Select File", options)

        # Tkinter部品の呼び出しを確認
        MockToplevel.assert_called_once_with(mock_tk_root)
        mock_toplevel_instance.grab_set.assert_called_once()
        MockListbox.assert_called_once()
        mock_listbox_instance.insert.assert_any_call(tk.END, f"{options[0][0]} ({options[0][1]})")
        mock_listbox_instance.insert.assert_any_call(tk.END, f"{options[1][0]} ({options[1][1]})")

        # 「選択」ボタンのコマンドを実行
        assert '選択' in button_commands
        button_commands['選択']()

        # selected_path に値がセットされたことを確認
        mock_string_var_instance.set.assert_called_once_with(options[0][1]) # <-- 値を直接渡す
        # ダイアログが破棄されたことを確認
        mock_toplevel_instance.destroy.assert_called_once()
        # ログメッセージの確認
        mock_logger_config.assert_called_once_with('info', f"File selection dialog: Select File -> Result: {options[0][1]}") # <-- 値を直接渡す
        # 警告が表示されないことを確認
        mock_messagebox_showwarning.assert_not_called()

        # notifications.pyのwait_windowはmock_tk_rootにパッチされているので、その呼び出しを確認
        mock_tk_root.wait_window.assert_called_once_with(mock_toplevel_instance)
        # 最終的な戻り値を検証
        assert result == options[0][1] # <-- 値を直接渡す


@patch.object(messagebox, 'showwarning') # show_warning のモックを一番下に持ってくる
@patch('tkinter.StringVar')
@patch('tkinter.Frame')
@patch('tkinter.Label')
@patch('tkinter.Button')
@patch('tkinter.Scrollbar')
@patch('tkinter.Listbox')
@patch('tkinter.Toplevel')
def test_show_file_selection_dialog_cancel(
    MockToplevel, MockListbox, MockScrollbar, MockButton, MockLabel, MockFrame, MockStringVar,
    mock_messagebox_showwarning, # これが一番最初の@patchに対応する引数になる
    mock_logger_config, mock_tk_root
):
    """ファイル選択ダイアログでキャンセルされた場合にNoneを返すかテスト"""
    mock_toplevel_instance = MockToplevel.return_value
    mock_string_var_instance = MockStringVar.return_value

    options = [("File A", "/path/to/fileA.txt")]

    # StringVar の get が "" を返すように設定 (キャンセル時の期待値)
    mock_string_var_instance.get.return_value = "" # <-- この行を追加

    button_commands = {}
    def mock_button_init(master, **kwargs):
        if 'command' in kwargs:
            button_commands[kwargs['text']] = kwargs['command']
        return MagicMock(_w=MagicMock())

    with patch('tkinter.Button', side_effect=mock_button_init):
        result = notifications.show_file_selection_dialog(mock_tk_root, "Select File", options)

        # 「キャンセル」ボタンのコマンドを実行
        assert 'キャンセル' in button_commands
        button_commands['キャンセル']()

        # selected_path に空文字列がセットされたことを確認
        mock_string_var_instance.set.assert_called_once_with("")
        # ダイアログが破棄されたことを確認
        mock_toplevel_instance.destroy.assert_called_once()
        # ログメッセージの確認
        # show_file_selection_dialog関数全体で1回のログを期待
        mock_logger_config.assert_called_once_with('info', "File selection dialog: Select File -> Result: Cancelled")
        # 警告が表示されないことを確認
        mock_messagebox_showwarning.assert_not_called()

        mock_tk_root.wait_window.assert_called_once_with(mock_toplevel_instance)
        assert result is None


@patch.object(messagebox, 'showwarning') # show_warning のモックを一番下に持ってくる
@patch('tkinter.StringVar')
@patch('tkinter.Frame')
@patch('tkinter.Label')
@patch('tkinter.Button')
@patch('tkinter.Scrollbar')
@patch('tkinter.Listbox')
@patch('tkinter.Toplevel')
def test_show_file_selection_dialog_no_selection_then_select(
    MockToplevel, MockListbox, MockScrollbar, MockButton, MockLabel, MockFrame, MockStringVar,
    mock_messagebox_showwarning, # これが一番最初の@patchに対応する引数になる
    mock_logger_config, mock_tk_root
):
    """ファイル選択ダイアログで何も選択せずに「選択」が押された後、警告が表示されるかテスト"""
    mock_toplevel_instance = MockToplevel.return_value
    mock_listbox_instance = MockListbox.return_value
    mock_string_var_instance = MockStringVar.return_value

    options = [("File A", "/path/to/fileA.txt")]

    # 初回は何も選択されていない状態をシミュレート
    mock_listbox_instance.curselection.return_value = ()
    
    # StringVar の get が "" を返すように設定 (何も選択されていない場合の期待値)
    mock_string_var_instance.get.return_value = "" # <-- この行を追加

    button_commands = {}
    def mock_button_init(master, **kwargs):
        if 'command' in kwargs:
            button_commands[kwargs['text']] = kwargs['command']
        return MagicMock(_w=MagicMock())

    with patch('tkinter.Button', side_effect=mock_button_init):
        # notifications.show_file_selection_dialog を呼び出す
        result = notifications.show_file_selection_dialog(mock_tk_root, "Select File", options)

        # 「選択」ボタンのコマンドを実行
        assert '選択' in button_commands
        button_commands['選択']()

        # notifications.show_warning が呼び出されたことを確認
        mock_messagebox_showwarning.assert_called_once_with("選択なし", "ファイルを選択してください。", parent=mock_toplevel_instance)

        # ログメッセージは「選択なし」の警告が出た時点でのもの (キャンセルされた結果)
        # notifications.py の on_select 関数が選択なしの場合にselected_path.set("")を呼び出すので、その結果を期待する
        mock_string_var_instance.set.assert_called_once_with("")
        # ログメッセージの確認
        # このテストケースでは、show_file_selection_dialog の最後で `selected_path.get()` が呼び出されるため、
        # `mock_string_var_instance.get.return_value = ""` を設定しておけば、ログは 'Cancelled' になるはず
        mock_logger_config.assert_called_once_with('info', "File selection dialog: Select File -> Result: Cancelled")
        
        # Tkinter Toplevel が破棄されていないことを確認 (警告が出ただけでダイアログは閉じないため)
        mock_toplevel_instance.destroy.assert_not_called()

        mock_tk_root.wait_window.assert_called_once_with(mock_toplevel_instance)
        assert result is None # 最終的にNoneが返ることを確認
        