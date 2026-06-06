# -*- mode: python ; coding: utf-8 -*-

import os
from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

# Get the absolute path to the current directory
base_dir = os.path.abspath('.')

# Collect data files
datas = [
    ('default_breaks.json', '.'),
    ('schemas', 'schemas')
]

# Add any additional data files from packages
# datas += collect_data_files('customtkinter')

a = Analysis(
    ['pylon.py'],
    pathex=[base_dir],  # Use absolute path to the script directory
    binaries=[],
    datas=datas,
    hiddenimports=[
        'customtkinter',
        'tkinter',
        'tkcalendar',
        'pyperclip',
        'json',
        'os',
        'datetime',
        'csv'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='Loneapp',
    debug=False,
    bootloader_ignore_signals=[],
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None
)
