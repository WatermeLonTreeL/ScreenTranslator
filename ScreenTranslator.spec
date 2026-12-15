# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all, collect_data_files, copy_metadata

cython_datas = collect_data_files('Cython', includes=['Utility/*'])
paddleocr_datas = collect_data_files('paddleocr', include_py_files=True)
shapely_datas, shapely_binaries, shapely_hiddenimports = collect_all('shapely')
pyclipper_datas, pyclipper_binaries, pyclipper_hiddenimports = collect_all('pyclipper')
skimage_datas, skimage_binaries, skimage_hiddenimports = collect_all('skimage')
lmdb_datas, lmdb_binaries, lmdb_hiddenimports = collect_all('lmdb')
rapidfuzz_datas, rapidfuzz_binaries, rapidfuzz_hiddenimports = collect_all('rapidfuzz')
scipy_datas, scipy_binaries, scipy_hiddenimports = collect_all('scipy')
paddle_datas, paddle_binaries, paddle_hiddenimports = collect_all('paddle')
imgaug_datas, imgaug_binaries, imgaug_hiddenimports = collect_all('imgaug')
visualdl_datas, visualdl_binaries, visualdl_hiddenimports = collect_all('visualdl')
imageio_datas, imageio_binaries, imageio_hiddenimports = collect_all('imageio')
metadata_datas = copy_metadata('imageio') + copy_metadata('scikit-image') + copy_metadata('scipy') + copy_metadata('paddleocr') + copy_metadata('imgaug')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=shapely_binaries + pyclipper_binaries + skimage_binaries + lmdb_binaries + rapidfuzz_binaries + scipy_binaries + paddle_binaries + imgaug_binaries + visualdl_binaries + imageio_binaries,
    datas=[('paddleocr_models', 'paddleocr_models')] + cython_datas + paddleocr_datas + shapely_datas + pyclipper_datas + skimage_datas + lmdb_datas + rapidfuzz_datas + scipy_datas + paddle_datas + imgaug_datas + visualdl_datas + imageio_datas + metadata_datas,
    hiddenimports=['keyring.backends.Windows', 'pynput.keyboard._win32', 'imghdr'] + shapely_hiddenimports + pyclipper_hiddenimports + skimage_hiddenimports + lmdb_hiddenimports + rapidfuzz_hiddenimports + scipy_hiddenimports + paddle_hiddenimports + imgaug_hiddenimports + visualdl_hiddenimports + imageio_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'pytest', 'torch', 'tensorflow', 'matplotlib', 'pandas',
        'IPython', 'jupyter', 'notebook', 'tensorboard',
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ScreenTranslator',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ScreenTranslator',
)
