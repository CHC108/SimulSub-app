#!/usr/bin/env python3
"""
SimulSub — 即時語音翻譯字幕
透過 ScreenCaptureKit 擷取系統音訊 → 語音辨識（Gemini Live / Whisper / Apple 語音辨識）→ LLM 翻譯 → 浮動字幕視窗

從原始碼執行：
1. pip install -r requirements.txt
2. 執行 python translator.py，在設定視窗填入 API key 或切換本機模式
"""

import multiprocessing

if __name__ == "__main__":
    # 包成 app 後 multiprocessing 的輔助行程會用 app 本身啟動，要在這裡分流，否則會再跑一次 main
    multiprocessing.freeze_support()
    from simulsub.app import main
    main()
