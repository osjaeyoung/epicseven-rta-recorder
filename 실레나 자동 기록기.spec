# -*- mode: python ; coding: utf-8 -*-
# Keep native libraries in a normal distribution folder. The Windows
# manifest requests elevation without extracting code into %TEMP%.
a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[(n, '.') for n in (
        'vision_data.npz', 'live_data.npz', 'ban_data.npz',
        'world_stats16.tpl', 'world_stats16.js', 'world_stats16.css',
        'stats_seed.json', 'stat_read.npz',
    )],
    hiddenimports=['stat_read', 'stat_faces'],
    excludes=['matplotlib', 'pandas', 'torch', 'scipy', 'pytest', 'setuptools', 'pip'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name='실레나 자동 기록기',
    debug=False,
    strip=False,
    upx=False,
    console=False,
    uac_admin=True,
    uac_uiaccess=False,
)
coll = COLLECT(
    exe, a.binaries, a.datas,
    strip=False, upx=False,
    name='EpicSeven-RTA-Recorder',
)
