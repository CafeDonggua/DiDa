# pyinstaller spec for Dida CLI

block_cipher = None

from pathlib import Path

project_root = Path(__file__).resolve().parent.parent

analysis = Analysis(
    ['dida/cli/main.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(analysis.pure, analysis.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.zipfiles,
    analysis.datas,
    name='dida',
    debug=False,
    strip=False,
    upx=True,
    console=True,
)
