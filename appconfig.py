# file-folder-cryptiontool\appconfig.py
"""
file folder cryption tool用
アプリケーションの定義変数項目を格納する専用モジュール
参照する定義はこのモジュールをインポートして設定する
このモジュールの配置は、必ずアプリケーションのメインスクリプトと同じディレクトリに置くこと

サフィクスの決まり（これ以上のアンダースコアの多用を避けるように）
<_FILENAME> ○○のファイル名に使う
<_FILEPATH> ○○のファイルパスに使う
<_DIRNAME> △△のディレクトリ名に使う
<_DIRPATH> △△のディレクトリパスに使う
<APP_NAME> わざわざアンダースコアで区切らない
"""
import os
import sys
from tkinter import StringVar

# 実行ファイルの絶対パスを取得
APP_FILEPATH = os.path.abspath(__file__)

# ベースディレクトリ (実行ファイルまたはスクリプトのディレクトリ)
# PyInstallerでビルドされる場合とスクリプトとして実行される場合の両方に対応
if getattr(sys, 'frozen', False): # PyInstallerでフリーズされた場合
    BASE_DIRPATH = os.path.dirname(sys.executable)
else: # スクリプトとして実行される場合
    BASE_DIRPATH = os.path.dirname(os.path.abspath(__file__))

# アプリケーションの基本情報
# これらの値はアプリケーションごとに変更してください
APPNAME = "FiFoCrTo"                    # アプリケーションの名称 保存ファイル名に使用するので日本語文字に注意
APPTITLE = "File Folder Cryption Tool"  # アプリケーションのタイトル名称
APPVERSION = "1.0"                      # アプリケーションのバージョン
APPAUTHOR = "Raiging Hearts"            # アプリケーション制作者の署名 必要に応じて
MAIL = "beraberatalk@gmail.com"         # アプリケーション制作者のメールアドレスがあれば
GITHUB = "GitHub未公開"                 # GitHubにリポジトリを公開していれば
LICENSE = "LICENSE.txt"                 # このアプリケーションのライセンス情報（LICENSEテキストのファイルリンクなど）
# 以後基本などがあれば情報追加

# アプリケーションデータの格納ディレクトリ
APPDATA_DIRNAME = f"{APPNAME}_appdata"
APPDATA_DIRPATH = os.path.join(BASE_DIRPATH, APPDATA_DIRNAME)

# アプリケーションの一般的な設定ファイル
SETTINGS_FILENAME = f"{APPNAME}_settings.json"
SETTINGS_FILEPATH = os.path.join(APPDATA_DIRPATH, SETTINGS_FILENAME)

# アプリケーションのログファイル
LOG_FILENAME = f"{APPNAME}.log"
LOG_FILEPATH = os.path.join(APPDATA_DIRPATH, LOG_FILENAME)

# アプリケーションのセキュアな設定ファイル
SECURESETTINGS_FILENAME = f"{APPNAME}_securesettings.json"
SECURESETTINGS_FILEPATH = os.path.join(APPDATA_DIRPATH, SECURESETTINGS_FILENAME)

# 暗号化キーの保存ファイル名
# securedata.pyで利用されます。アプリケーションごとに変更してください。
ENCRYPTIONKEY_FILENAME = f"{APPNAME.lower()}_enc.key"
ENCRYPTIONKEY_FILEPATH = os.path.join(APPDATA_DIRPATH, ENCRYPTIONKEY_FILENAME)

# ファイルの入力と出力の定義（ハードコーディングタイプ）
# ベースディレクトリに入出力用のフォルダを利用者に用意させる想定
INPUT_DIRPATH = os.path.join(BASE_DIRPATH, "input_file")
OUTPUT_DIRPATH = os.path.join(BASE_DIRPATH, "output_file")
# 他のパターンタイプも定義したいところ

# 暗号化･復号化処理済みの出力フォルダ用サフィックス
ENCRYPTED_SUFFIX = "_encrypt"
DECRYPTED_SUFFIX = "_decrypt"

# デフォルト設定値 (settingsmanager.pyで利用される場合の例)
DEFAULT_SETTINGS = {
    "last_target_path": "None",              # 処理対象として指定していたフォルダのパス
    "file_default_mode": "e",                # ファイル･フォルダのデフォルト処理モード
    "text_default_mode": "e",                # テキスト文章のデフォルト処理モード
    "file_default_key_method": "password",   # ファイル･フォルダ処理用のデフォルト暗号化形式
    "text_default_key_method": "password",   # テキスト文章処理用のデフォルト暗号化形式
}

# セキュアデフォルト設定値 (secure_settingsmanager.pyで利用される場合の例)
SECUREDEFAULT_SETTINGS = {
    "saved_password": "None",   #デフォルトパスワード
    "saved_AESkey": "None",     #デフォルトAESキー
    "saved_RSAkey": "None",     #デフォルトRSAキー
    "saved_PGPkey": "None",     #デフォルトPGPキー
}

# ファイル･フォルダ処理用キー生成方式の選択リストttk.OptionMenu("value1", "value2", "value3")
FIFO_KEYMETHODS = (
    "パスワード暗号",
    "共通鍵暗号",
    "公開鍵暗号",
    "PGP公開鍵暗号",
    "パスワード暗号と公開鍵",
    "パスワード暗号とPGP公開鍵",
    "共通鍵と公開鍵",
    "共通鍵とPGP公開鍵",
)

# テキスト処理用キー生成方式の選択リスト
TEXT_KEYMETHODS = (
    "パスワード暗号",
    "共通鍵暗号",
    "公開鍵暗号",
    "PGP公開鍵暗号",
    "パスワード暗号と公開鍵",
    "パスワード暗号とPGP公開鍵",
    "共通鍵と公開鍵",
    "共通鍵とPGP公開鍵",
)

# 暗号化形式のラベルと値の定義辞書("key": "value",)
KEYMETHODS_DICT = {
    "パスワード暗号": "password",
    "共通鍵暗号": "AES",
    "公開鍵暗号": "RSA",
    "PGP公開鍵暗号": "PGP",
    "パスワード暗号と公開鍵": "passwordRSA",
    "パスワード暗号とPGP公開鍵": "password_PGP",
    "共通鍵と公開鍵": "AES_RSA",
    "共通鍵とPGP公開鍵": "AES_PGP",
}

