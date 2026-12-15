# 打包成 macOS app：
#   一般版（只有 Gemini Live）：在沒裝 torch／mlx 的乾淨虛擬環境裡執行
#     python -m PyInstaller --noconfirm SimulSub.spec
#   完整版（多帶 Whisper 本機辨識）：在裝了 mlx-whisper、torch 的環境裡執行
#     SIMULSUB_FULL=1 python -m PyInstaller --noconfirm SimulSub.spec
import os
import platform
import re
import shutil
import subprocess
from PyInstaller.utils.hooks import collect_all, collect_data_files

FULL = os.environ.get("SIMULSUB_FULL") == "1"

with open(os.path.join(SPECPATH, "simulsub", "config.py"), encoding="utf-8") as f:
    VERSION = re.search(r'^VERSION = "(.+?)"', f.read(), re.M).group(1)

datas = collect_data_files("opencc") + [(os.path.join(SPECPATH, "assets", "menubar.png"), "assets")]
binaries, hiddenimports = [], []
_mac_major = int((platform.mac_ver()[0] or "0").split(".")[0] or 0)
if _mac_major >= 26 and shutil.which("swiftc"):
    _helper_out = os.path.join(SPECPATH, "build", "apple_speech")
    os.makedirs(os.path.dirname(_helper_out), exist_ok=True)
    subprocess.run(["swiftc", "-O", "-parse-as-library",
                    os.path.join(SPECPATH, "simulsub", "apple_speech.swift"), "-o", _helper_out], check=True)
    binaries.append((_helper_out, "assets"))
if FULL:    # mlx 的 Metal 檔、mlx_whisper 的 mel／tokenizer 資料都要整包帶上
    for pkg in ("mlx", "mlx_whisper"):
        d, b, h = collect_all(pkg)
        datas += d; binaries += b; hiddenimports += h

a = Analysis(
    [os.path.join(SPECPATH, "translator.py")],
    pathex=[SPECPATH],
    datas=datas,
    binaries=binaries,
    hiddenimports=hiddenimports,
    excludes=["pytest"] if FULL else ["torch", "mlx", "mlx_whisper", "pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="SimulSub", console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="SimulSub")
app = BUNDLE(
    coll,
    name="SimulSub.app",
    icon=os.path.join(SPECPATH, "assets", "SimulSub.icns"),
    bundle_identifier="io.github.simulsub",
    version=VERSION,
    info_plist={
        "NSHighResolutionCapable": True,
        "LSMinimumSystemVersion": "14.0",
    },
)
