# -*- mode: python ; coding: utf-8 -*-
import sys

icon_file = 'datly_logo.icns' if sys.platform == 'darwin' else 'datly_logo.ico'

a = Analysis(
    ['main.pyw'],
    pathex=[],
    binaries=[],
    datas=[
        ('datly_logo.png', '.'),
        ('datly_logo.ico', '.'),
    ],
    hiddenimports=[
        'pro_dialog', 'database', 'scale_driver', 'cryptography', 'cryptography.fernet',
        'tkcalendar', 'babel.numbers', 'PIL._tkinter_finder', 'openpyxl', 'reportlab',
        'mac_button_fix', 'touch_button_sizing', 'window_fit', 'date_fix', 'virtual_keyboard', 'classification_extras',
        'hardware_settings_view', 'serial.tools.list_ports',
    ] + (['win32print', 'win32ui'] if sys.platform == 'win32' else []),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['torch', 'torchvision', 'torchaudio', 'pandas', 'scipy', 'IPython', 'jedi', 'kivy'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Datly',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    icon=icon_file,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Datly',
)

if sys.platform == 'darwin':
    app = BUNDLE(
        coll,
        name='Datly.app',
        icon='datly_logo.icns',
        bundle_identifier='com.datly.pos',
    )
