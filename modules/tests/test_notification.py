# file-folder-cryptiontool\modules\tests\test_notifications.py

import os
import sys
import tkinter as tk
from tkinter import messagebox, simpledialog
from unittest.mock import MagicMock, patch

import pytest

# プロジェクトルートをsys.pathに追加してモジュールをインポート可能にする
# test_notifications.py -> modules -> project_root
current_file_path = os.path.abspath(__file__)
project_root_for_import = os.path.abspath(os.path.join(os.path.dirname(current_file_path), '..', '..'))
if project_root_for_import not in sys.path:
    sys.path.insert(0, project_root_for_import)

# テスト対象モジュールをインポート
from modules import notifications


# loggerconfigのモック
@pytest.fixture(autouse=True)
def mock_logger_config():
    with patch('modules.notifications._get_logger_config_log_message') as mock_get_log_message:
        mock_log_message = MagicMock()
        mock_get_log_message.return_value = mock_log_message
        yield mock_log_message

@pytest.fixture
def mock_tk_root():
    """テスト用のTkinterルートウィンドウを作成し、テスト後に破棄するフィクスチャ"""
    root = tk.Tk()
    root.withdraw() # ウィンドウを非表示にする
    yield root
    root.destroy()

@patch('tkinter.messagebox.showinfo')
def test_show_info(mock_showinfo, mock_logger_config, mock_tk_root):
    """show_info関数がshowinfoを呼び出し、ログを記録するかテスト"""
    title = "Test Info"
    message = "This is an info message."
    notifications.show_info(title, message, parent=mock_tk_root)
    mock_showinfo.assert_called_once_with(title, message, parent=mock_tk_root)
    mock_logger_config.assert_called_once_with('info', f"Info dialog displayed: {title} - {message}")

@patch('tkinter.messagebox.showwarning')
def test_show_warning(mock_showwarning, mock_logger_config, mock_tk_root):
    """show_warning関数がshowwarningを呼び出し、ログを記録するかテスト"""
    title = "Test Warning"
    message = "This is a warning message."
    notifications.show_warning(title, message, parent=mock_tk_root)
    mock_showwarning.assert_called_once_with(title, message, parent=mock_tk_root)
    mock_logger_config.assert_called_once_with('warning', f"Warning dialog displayed: {title} - {message}")

@patch('tkinter.messagebox.showerror')
def test_show_error(mock_showerror, mock_logger_config, mock_tk_root):
    """show_error関数がshowerrorを呼び出し、ログを記録するかテスト"""
    title = "Test Error"
    message = "This is an error message."
    notifications.show_error(title, message, parent=mock_tk_root)
    mock_showerror.assert_called_once_with(title, message, parent=mock_tk_root)
    mock_logger_config.assert_called_once_with('error', f"Error dialog displayed: {title} - {message}")

@patch('tkinter.messagebox.askyesno', return_value=True)
def test_ask_yes_no_yes(mock_askyesno, mock_logger_config, mock_tk_root):
    """ask_yes_no関数がTrueを返すかテスト"""
    title = "Test Ask"
    message = "Continue?"
    result = notifications.ask_yes_no(title, message, parent=mock_tk_root)
    mock_askyesno.assert_called_once_with(title, message, parent=mock_tk_root)
    assert result is True
    mock_logger_config.assert_called_once_with('info', f"Yes/No dialog: {title} - {message} -> Result: True")

@patch('tkinter.messagebox.askyesno', return_value=False)
def test_ask_yes_no_no(mock_askyesno, mock_logger_config, mock_tk_root):
    """ask_yes_no関数がFalseを返すかテスト"""
    title = "Test Ask"
    message = "Continue?"
    result = notifications.ask_yes_no(title, message, parent=mock_tk_root)
    mock_askyesno.assert_called_once_with(title, message, parent=mock_tk_root)
    assert result is False
    mock_logger_config.assert_called_once_with('info', f"Yes/No dialog: {title} - {message} -> Result: False")

@patch('tkinter.simpledialog.askstring', return_value="user_input")
def test_ask_string_input(mock_askstring, mock_logger_config, mock_tk_root):
    """ask_string関数が文字列を返すかテスト"""
    title = "Input"
    prompt = "Enter something:"
    result = notifications.ask_string(title, prompt, parent=mock_tk_root)
    mock_askstring.assert_called_once_with(title, prompt, initialvalue=None, show='*', parent=mock_tk_root)
    assert result == "user_input"
    mock_logger_config.assert_called_once_with('info', f"String input dialog: {title} - Prompt: {prompt} -> Input: **********") # show='*' の場合

@patch('tkinter.simpledialog.askstring', return_value=None)
def test_ask_string_cancel(mock_askstring, mock_logger_config, mock_tk_root):
    """ask_string関数がNoneを返すかテスト (キャンセル時)"""
    title = "Input"
    prompt = "Enter something:"
    result = notifications.ask_string(title, prompt, parent=mock_tk_root)
    mock_askstring.assert_called_once_with(title, prompt, initialvalue=None, show='*', parent=mock_tk_root)
    assert result is None
    mock_logger_config.assert_called_once_with('info', f"String input dialog: {title} - Prompt: {prompt} -> Input: None")

@patch('tkinter.Toplevel')
@patch('tkinter.Listbox')
@patch('tkinter.Scrollbar')
@patch('tkinter.Button')
@patch('tkinter.Label')
@patch('tkinter.Frame')
@patch('tkinter.messagebox.showwarning')
def test_show_file_selection_dialog(mock_showwarning, MockFrame, MockLabel, MockButton, MockScrollbar, MockListbox, MockToplevel, mock_logger_config, mock_tk_root):
    """show_file_selection_dialog関数がダイアログを表示し、選択を処理するかテスト"""
    options = [("File A", "/path/to/file_a.txt"), ("File B", "/path/to/file_b.txt")]

    # ToplevelとListboxのモックインスタンスを設定
    mock_toplevel_instance = MagicMock()
    MockToplevel.return_value = mock_toplevel_instance
    mock_listbox_instance = MagicMock()
    MockListbox.return_value = mock_listbox_instance

    # on_selectが呼ばれたときにselected_pathが設定されるようにモック
    # on_selectが選択を処理し、dialog.destroy()を呼び出すことをシミュレート
    def mock_on_select_command():
        mock_listbox_instance.curselection.return_value = (0,) # 最初の項目を選択
        # selected_path.set(options[0][1]) # これは内部で処理されるので、モックでは直接設定しない
        mock_toplevel_instance.destroy()

    # Buttonのcommandが呼ばれたときに、そのコマンドが実行されるようにモック
    def mock_button_init(parent, text, command):
        if text == "選択":
            mock_button_select = MagicMock()
            mock_button_select.configure_mock(command=mock_on_select_command)
            return mock_button_select
        return MagicMock() # その他のボタン

    with patch('tkinter.Button', side_effect=mock_button_init):
        # selected_pathをモックして、結果を取得できるようにする
        with patch('tkinter.StringVar') as MockStringVar:
            mock_string_var_instance = MagicMock()
            MockStringVar.return_value = mock_string_var_instance
            mock_string_var_instance.get.return_value = options[0][1] # 選択されたパスを返すように設定

            result = notifications.show_file_selection_dialog(mock_tk_root, "Select File", options)

            MockToplevel.assert_called_once()
            mock_toplevel_instance.grab_set.assert_called_once()
            MockListbox.assert_called_once()
            mock_listbox_instance.insert.assert_any_call(tk.END, f"{options[0][0]} ({options[0][1]})")
            mock_listbox_instance.insert.assert_any_call(tk.END, f"{options[1][0]} ({options[1][1]})")
            
            # 選択ボタンが押されたことをシミュレートするために、手動でコマンドを実行
            # (これは実際のTkinterイベントループをシミュレートするものではないが、ロジックの呼び出しを確認)
            for call_args in MockButton.call_args_list:
                if call_args[1]['text'] == '選択':
                    call_args[1]['command']() # 選択ボタンのコマンドを実行
                    break

            mock_toplevel_instance.destroy.assert_called_once() # ダイアログが閉じられたことを確認
            assert result == options[0][1]
            mock_logger_config.assert_called_once_with('info', f"File selection dialog: Select File -> Result: {options[0][1]}")

