"""翻譯螢幕文字：框選畫面、用 macOS 內建的文字辨識讀出文字，以及全域快速鍵。"""

import os
import ctypes
import tempfile
import subprocess

# macOS 文字辨識的語言代碼；沒列到的交給系統自動判斷
_OCR_LANGS = {"ja": ["ja-JP", "en-US"], "en": ["en-US"], "ko": ["ko-KR", "en-US"],
              "zh": ["zh-Hans", "zh-Hant", "en-US"], "yue": ["zh-Hant", "zh-Hans", "en-US"],
              "es": ["es-ES"], "fr": ["fr-FR"], "de": ["de-DE"], "it": ["it-IT"], "pt": ["pt-BR"]}


def recognize_text(path: str, src: str) -> str:
    import Vision
    from Foundation import NSURL
    handler = Vision.VNImageRequestHandler.alloc().initWithURL_options_(NSURL.fileURLWithPath_(path), {})
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    if src in _OCR_LANGS:
        req.setRecognitionLanguages_(_OCR_LANGS[src])
    else:
        req.setAutomaticallyDetectsLanguage_(True)
    handler.performRequests_error_([req], None)
    return "\n".join(r.topCandidates_(1)[0].string() for r in (req.results() or []))


def recognize_rows(path: str, src: str) -> list[str]:
    """由上到下的每一列文字；同一列被拆開的片段接回一行。"""
    import Vision
    from Foundation import NSURL
    handler = Vision.VNImageRequestHandler.alloc().initWithURL_options_(NSURL.fileURLWithPath_(path), {})
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    if src in _OCR_LANGS:
        req.setRecognitionLanguages_(_OCR_LANGS[src])
    else:
        req.setAutomaticallyDetectsLanguage_(True)
    handler.performRequests_error_([req], None)
    items = []      # (上緣, 下緣, 左緣, 文字)，座標原點在左下
    for r in req.results() or []:
        c = r.topCandidates_(1)
        if c:
            (x, y), (w, h) = r.boundingBox()
            items.append((y + h, y, x, c[0].string()))
    items.sort(key=lambda i: -(i[0] + i[1]))
    rows = []
    for top, bottom, x, text in items:
        mid = (top + bottom) / 2
        if rows and rows[-1][1] <= mid <= rows[-1][0]:
            rows[-1][2].append((x, text))
        else:
            rows.append([top, bottom, [(x, text)]])
    return [" ".join(t for _, t in sorted(parts)) for _, _, parts in rows]


def capture_region(rect: tuple[int, int, int, int], src: str) -> list[str]:
    """不出聲地拍下螢幕上的 (x, y, 寬, 高)，回傳 recognize_rows 的結果。"""
    fd, path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        subprocess.run(["screencapture", "-x", "-R", ",".join(map(str, rect)), path])
        return recognize_rows(path, src)
    finally:
        os.remove(path)


def pick_screen_text(src: str) -> str | None:
    """讓使用者框選畫面；按 Esc 取消回 None，框到的地方沒有字回空字串。"""
    fd, path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    os.remove(path)
    try:
        subprocess.run(["screencapture", "-i", "-x", path])
        if not os.path.exists(path):
            return None
        return recognize_text(path, src)
    finally:
        if os.path.exists(path):
            os.remove(path)


# ── 全域快速鍵：Carbon 的 RegisterEventHotKey，不需要「輔助使用」權限 ──
KEY_T, CONTROL, OPTION = 17, 0x1000, 0x0800     # ⌃⌥T

_carbon = None
_keep = []      # 回呼與 hotkey 參考要一直留著，被回收就會當掉或失效


class _EventTypeSpec(ctypes.Structure):
    _fields_ = [("eventClass", ctypes.c_uint32), ("eventKind", ctypes.c_uint32)]


class _HotKeyID(ctypes.Structure):
    _fields_ = [("signature", ctypes.c_uint32), ("id", ctypes.c_uint32)]


def register_hotkey(callback, key: int = KEY_T, modifiers: int = CONTROL | OPTION) -> bool:
    """按下快速鍵時在主執行緒呼叫 callback()；註冊失敗回 False。"""
    global _carbon
    if _carbon is None:
        _carbon = ctypes.CDLL("/System/Library/Frameworks/Carbon.framework/Carbon")
        _carbon.GetApplicationEventTarget.restype = ctypes.c_void_p
    handler_type = ctypes.CFUNCTYPE(ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)

    def on_event(_call, _event, _data):
        callback()
        return 0
    handler = handler_type(on_event)
    target = ctypes.c_void_p(_carbon.GetApplicationEventTarget())
    spec = _EventTypeSpec(int.from_bytes(b"keyb", "big"), 5)     # kEventHotKeyPressed
    if _carbon.InstallEventHandler(target, handler, 1, ctypes.byref(spec), None, None) != 0:
        return False
    ref = ctypes.c_void_p()
    status = _carbon.RegisterEventHotKey(key, modifiers, _HotKeyID(int.from_bytes(b"SmSb", "big"), 1),
                                         target, 0, ctypes.byref(ref))
    _keep.extend([handler, ref])
    return status == 0
