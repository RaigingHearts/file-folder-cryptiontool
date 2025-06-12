# -*- mode: python ; coding: utf-8 -*-

import sys
import os

# プロジェクトのルートディレクトリをsys.pathに追加
# これにより、PyInstallerがappconfigやmodulesを正しく見つけられるようにする
# appconfig.py がプロジェクトルートにあると仮定
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# modules フォルダも path に追加
modules_path = os.path.join(project_root, 'modules')
if modules_path not in sys.path:
    sys.path.insert(0, modules_path)

# appconfig をインポート (SPECファイル内でパス解決のために必要)
import appconfig

block_cipher = None


a = Analysis(
    ['main.py'],
    pathex=[project_root], # ここにmain.pyのあるディレクトリを指定
    binaries=[],
    datas=[], # Appdataフォルダは実行時に作成するため、含めない
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    winservice=None,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# 重要な変更点: pathex=[project_root] を指定し、
# appconfig と modules フォルダがルートから正しくインポートされるようにする
# また、collect_submodules で modules 内のモジュールを収集させる
a.console = True # コンソールウィンドウを表示する場合
# a.console = False # GUIアプリケーションでコンソールを表示しない場合

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=appconfig.APP_NAME, # appconfigからアプリケーション名を取得
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True, # 実行ファイルを圧縮
    console=False, # GUIアプリケーションなのでコンソールは非表示 (Trueにすると表示)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name=appconfig.APP_NAME,
)