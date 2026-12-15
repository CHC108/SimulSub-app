"""SimulSub 的純函數測試。

案例幾乎都來自實際踩過的 bug，不是憑空想的——每個 assert 背後都有一次
「翻譯壞掉」的經驗，用來鎖住那個行為不再回歸。

測試資料一律用中性佔位詞（foo／bar／baz），不用真實詞彙表內容：
測的是邏輯，不該跟著使用者資料變動。

不需要 API key、音訊裝置或 GPU：

    pip install -r requirements-dev.txt
    pytest
"""
import json
import os
import queue

import pytest
from simulsub import app, asr, config, llm, textproc, ui


# ─────────────────────────────────────────────────────────────
# clean_translation：把模型偶爾吐出的「說明體」壓回單行字幕
#
# 實際事故：模型某次輸出「譯文 + 一段說明」，那筆進了 few-shot history
# 之後，後續每一句都照抄該格式，而壞結果又進 history，自我增強停不下來。
# ─────────────────────────────────────────────────────────────
class TestCleanTranslation:
    def test_clean_single_line_enters_history(self):
        out, is_clean = textproc.clean_translation("今天天氣不錯。")
        assert out == "今天天氣不錯。"
        assert is_clean is True

    def test_romaji_annotation_stripped(self):
        out, is_clean = textproc.clean_translation(
            "明天要去たなか（Tanaka）的店")
        assert out == "明天要去たなか的店"
        assert is_clean is True

    def test_laughter_annotation_stripped(self):
        out, is_clean = textproc.clean_translation("這部電影太好笑了（笑）")
        assert out == "這部電影太好笑了"
        assert is_clean is True

    def test_latex_math_markers_stripped_content_kept(self):
        out, is_clean = textproc.clean_translation("我最喜歡 $ABC$ 這個牌子")
        assert out == "我最喜歡 ABC 這個牌子"
        assert is_clean is True

    def test_tail_particle_noise_normalized(self):
        out, is_clean = textproc.clean_translation("你吃過了嗎ねぇ？這個捏—我們明天再說呢なぁ")
        assert out == "你吃過了嗎？這個呢—我們明天再說呢"
        assert is_clean is True

    def test_untranslated_mitaina_tail_dropped(self):
        out, _ = textproc.clean_translation("這家店是不是只有週末才開啊みたいな")
        assert out == "這家店是不是只有週末才開啊"

    def test_tail_particles_kept_for_japanese_target(self, monkeypatch):
        ja = next(o for o in config.LANGUAGE_OPTIONS["tgt"] if o["code"] == "ja")
        monkeypatch.setattr(config, "tgt_lang", ja)
        out, _ = textproc.clean_translation("すごい綺麗ね")
        assert out == "すごい綺麗ね"

    def test_single_kana_is_trivial(self):
        assert textproc.is_trivial("は")
        assert textproc.is_trivial("え？")
        assert textproc.is_trivial("と、")
        assert not textproc.is_trivial("はい")
        assert not textproc.is_trivial("字")       # 單一漢字可能有意思，照翻
        assert not textproc.is_trivial("。")

    def test_nie_as_verb_kept(self):
        out, _ = textproc.clean_translation("幫我捏一下肩膀")
        assert out == "幫我捏一下肩膀"

    def test_chinese_paren_kept_but_blocked_from_history(self):
        # 括號內才是譯文的情況（外面是 ASR 聽錯的日文）。砍掉只剩沒翻的日文，
        # 所以照樣顯示，但不准進 history。
        out, is_clean = textproc.clean_translation("ねこ（貓）真的很可愛")
        assert out == "ねこ（貓）真的很可愛"
        assert is_clean is False

    def test_echoed_source_with_bold_blocked_from_history(self):
        # 原文複述的那一行照樣保留，但整段是說明體，不進 history。
        raw = "foo bar baz\n\n**這是第三個**"
        out, is_clean = textproc.clean_translation(raw)
        assert out == "foo bar baz"
        assert is_clean is False

    def test_header_line_skipped_not_truncated(self):
        # 最常見的壞格式：標題 + 真譯文 + 說明。
        # 一開始寫成「遇到標記就整段截斷」，結果把中間可用的譯文也丟了。
        raw = "繁體中文口語譯文：\n\n「這個啊，應該是第三個」\n\n**說明：**\n- 「foo」：這個"
        out, is_clean = textproc.clean_translation(raw)
        assert out == "這個啊，應該是第三個"
        assert is_clean is False

    def test_model_question_discarded_entirely(self):
        raw = "我需要更多上下文才能準確翻譯「foo baz」。\n\n這個短句有幾種可能的理解：\n\n1. 變成這樣了"
        out, is_clean = textproc.clean_translation(raw)
        assert out == ""          # 救不回來就不要顯示
        assert is_clean is False

    def test_first_candidate_only(self):
        # 素材不含原文複述，免得測到的不是候選挑選。
        raw = "**這樣了**\n\n或\n\n**變成這樣了**"
        out, _ = textproc.clean_translation(raw)
        assert out == "這樣了"

    def test_empty_input(self):
        assert textproc.clean_translation("") == ("", False)

    # ── 模型洩漏 markup ──
    # 模型偶爾會把思考區塊的結束標記吐進譯文，字幕上就直接顯示那段標籤。
    def test_stray_tag_only_discarded(self):
        out, is_clean = textproc.clean_translation("</i></thought")
        assert out == ""          # 不要把標籤片段當字幕顯示
        assert is_clean is False

    def test_paired_thought_block_removed_translation_kept(self):
        raw = "<thought>讓我想想這句怎麼翻</thought>這是今天的晚餐"
        out, _ = textproc.clean_translation(raw)
        assert out == "這是今天的晚餐"

    def test_stray_formatting_tag_stripped(self):
        out, _ = textproc.clean_translation("<i>今天天氣不錯</i>")
        assert out == "今天天氣不錯"

    @pytest.mark.parametrize("text", ["價格是 3<5 的關係", "他說 <3 表示喜歡", "a > b 成立"])
    def test_angle_brackets_that_are_not_tags_preserved(self, text):
        # 只比對「< + 英文字母」開頭，數學符號與顏文字要原樣保留。
        out, _ = textproc.clean_translation(text)
        assert out == text


# ─────────────────────────────────────────────────────────────
# common_prefix：兩次辨識都同意的部分才算「已確認」
#
# 對成長中的緩衝重複辨識時，尾端常先猜錯再修正——同一句話在下一輪辨識裡
# 尾巴會被改寫。錯的那版一旦顯示出去就造成字幕跳動，所以只採信連續兩次
# 一致的前綴。
# ─────────────────────────────────────────────────────────────
class TestCommonPrefix:
    def test_tail_guessed_wrong_then_corrected(self):
        a = "foo, bar, baz, foobar"
        b = "foo, bar, baz, foobaz"
        assert textproc.common_prefix(a, b) == "foo, bar, baz, fooba"

    def test_identical(self):
        assert textproc.common_prefix("abcde", "abcde") == "abcde"

    def test_monotonic_growth_prefix_is_shorter_one(self):
        assert textproc.common_prefix("foo", "foo, bar") == "foo"

    def test_differs_at_first_char(self):
        assert textproc.common_prefix("abc", "xyz") == ""

    def test_empty_string(self):
        assert textproc.common_prefix("", "abc") == ""


# ─────────────────────────────────────────────────────────────
# apply_glossary：專有名詞在送進 LLM「之前」就替換掉
# ─────────────────────────────────────────────────────────────
class TestApplyGlossary:
    @pytest.fixture(autouse=True)
    def _glossary(self):
        saved = dict(textproc.GLOSSARY)
        textproc.GLOSSARY.clear()
        textproc.GLOSSARY.update({
            "foobar": "霍格福加",   # 長詞
            "bar": "福加",          # 短詞，是長詞的後綴
        })
        yield
        textproc.GLOSSARY.clear()
        textproc.GLOSSARY.update(saved)

    def test_longer_key_wins_over_shorter(self):
        # 若先套用短詞 bar，長詞 foobar 就再也對不上了。
        assert textproc.apply_glossary("foobar!") == "霍格福加!"

    def test_short_key_alone_still_replaced(self):
        assert textproc.apply_glossary("bar!") == "福加!"

    def test_no_match_returns_unchanged(self):
        s = "bazbaz!"
        assert textproc.apply_glossary(s) == s

    def test_values_contain_no_key_to_avoid_chaining(self):
        # 值裡若含有另一個 key，會被下一輪再替換一次，產生錯誤結果。
        for value in textproc.GLOSSARY.values():
            for key in textproc.GLOSSARY:
                assert key not in value, f"{value!r} 含有 key {key!r}，會連鎖替換"


# ─────────────────────────────────────────────────────────────
# 幻覺過濾
# ─────────────────────────────────────────────────────────────
class TestHallucination:
    """測的是機制（句末標點剝除、集合比對），不是黑名單的實際詞條。

    所以這裡暫時換掉 HALLUCINATION_PHRASES 的內容——詞條會隨實際遇到的
    幻覺增加，測試不該跟著它變動。
    """

    @pytest.fixture(autouse=True)
    def _phrases(self):
        saved = set(textproc.HALLUCINATION_PHRASES)
        textproc.HALLUCINATION_PHRASES.clear()
        textproc.HALLUCINATION_PHRASES.add("thanks for watching")
        yield
        textproc.HALLUCINATION_PHRASES.clear()
        textproc.HALLUCINATION_PHRASES.update(saved)

    def test_blacklisted_phrase(self):
        assert textproc.is_hallucination("thanks for watching")

    def test_trailing_punctuation_does_not_evade(self):
        # 早期的 bug：直接做集合比對，多一個句點就漏網。
        assert textproc.is_hallucination("thanks for watching。")
        assert textproc.is_hallucination("thanks for watching！")

    def test_normal_sentence_not_flagged(self):
        assert not textproc.is_hallucination("foo bar baz")


class TestDeduplicateRepetition:
    """辨識在靜音或雜訊時會吐出重複片段。"""

    def test_multi_char_segment_repeated(self):
        assert textproc.deduplicate_repetition("foofoofoofoo") == "foo"

    @pytest.mark.parametrize("n", range(5, 12))
    def test_long_run_of_same_char_collapses_to_one(self, n):
        # 修正前：兩條 regex 的順序讓 6~10 個同字只會被壓成 2~4 個。
        # 多字元規則先跑，會把同一個字 ×6 當成兩字一組 ×3 壓成兩個字，
        # 剩下的長度就不到單字元規則的門檻了。
        assert textproc.deduplicate_repetition("a" * n) == "a"

    def test_short_run_below_threshold_untouched(self):
        for n in range(2, 5):
            assert textproc.deduplicate_repetition("a" * n) == "a" * n

    def test_normal_sentence_untouched(self):
        s = "foo bar baz"
        assert textproc.deduplicate_repetition(s) == s


class TestPromptEcho:
    """辨識會把 initial_prompt 原封吐回來當結果。

    門檻是實際校準過的，調寬會開始誤殺真的喊到提示詞的情況。
    """
    PROMPT = "foofoo barbar bazbaz"

    def test_exact_prompt_phrase_echoed(self):
        phrases = textproc.split_prompt_phrases(self.PROMPT)
        assert textproc.is_prompt_echo("foofoo", self.PROMPT, phrases, no_speech_prob=0.5)

    def test_multiple_phrase_hits_ignore_no_speech_prob(self):
        phrases = textproc.split_prompt_phrases(self.PROMPT)
        assert textproc.is_prompt_echo("foofoo barbar", self.PROMPT, phrases, no_speech_prob=0.0)

    def test_normal_sentence_not_dropped(self):
        phrases = textproc.split_prompt_phrases(self.PROMPT)
        assert not textproc.is_prompt_echo("abcdefghij",
                                    self.PROMPT, phrases, no_speech_prob=0.0)

    def test_no_prompt_means_no_verdict(self):
        assert not textproc.is_prompt_echo("anything", "", [], no_speech_prob=0.9)


class TestBuildBgNote:
    """自動背景與手打背景的組裝。手打的那段是錨點，不能被自動總結蓋掉。"""

    def test_manual_context_only(self):
        assert llm.build_bg_note("foo 節目", "") == "內容背景：foo 節目。"

    def test_auto_summary_appended_after_manual(self):
        out = llm.build_bg_note("foo 節目", "在聊 bar 的話題")
        assert out == "內容背景：foo 節目。在聊 bar 的話題。"

    def test_manual_context_always_first(self):
        out = llm.build_bg_note("foo 節目", "在聊 bar 的話題")
        assert out.index("foo 節目") < out.index("在聊 bar 的話題")

    def test_auto_summary_only(self):
        assert llm.build_bg_note("", "在聊 bar 的話題") == "內容背景：在聊 bar 的話題。"

    def test_both_empty_omits_section(self):
        # 不要送出空的「內容背景：。」白佔 token
        assert llm.build_bg_note("", "") == ""

    def test_oversized_summary_truncated_before_write(self):
        # 這段字會跟著每一次翻譯送出，長度直接等於成本
        long = "a" * 200
        assert len(long[:config.AUTO_CONTEXT_MAXLEN]) == config.AUTO_CONTEXT_MAXLEN
        out = llm.build_bg_note("foo 節目", long[:config.AUTO_CONTEXT_MAXLEN])
        assert len(out) <= len("內容背景：foo 節目。。") + config.AUTO_CONTEXT_MAXLEN


class TestShouldSummarize:
    """自動背景的更新閘門。"""

    def test_not_enough_new_lines_skips(self):
        assert not llm.should_summarize(count=10, seen=0)

    def test_enough_new_lines_updates(self):
        assert llm.should_summarize(count=config.AUTO_CONTEXT_MIN_LINES, seen=0)

    def test_still_updates_after_buffer_fills(self):
        # 回歸測試：原本用 len(_recent) 當進度，deque 滿了之後長度恆為 maxlen，
        # 差值永遠 0，總結會在緩衝塞滿（約 8 分鐘）後永久停擺。
        full = config._recent.maxlen
        assert llm.should_summarize(count=full + config.AUTO_CONTEXT_MIN_LINES, seen=full)

    def test_no_consecutive_recompute(self):
        assert not llm.should_summarize(count=500, seen=500)


class TestLooksIncomplete:
    """判定定稿是不是斷在句子中間。寧可漏判也不要誤判——誤判會把兩句黏成一句。"""

    @pytest.mark.parametrize("text", ["ほげふがを", "ほげふがけど", "ほげふがから",
                                      "ほげふがので", "ほげふが、", "ほげふが…"])
    def test_connective_tail_is_incomplete(self, text):
        assert textproc.looks_incomplete(text)

    @pytest.mark.parametrize("text", ["ほげふがです", "ほげふがました", "ほげふが。",
                                      "ほげふが？", "ほげふがね"])
    def test_sentence_final_is_complete(self, text):
        assert not textproc.looks_incomplete(text)

    def test_trailing_space_ignored(self):
        assert textproc.looks_incomplete("ほげふがけど 　")

    def test_empty_is_complete(self):
        # 空字串不該被當成「等下一段」，否則會卡住
        assert not textproc.looks_incomplete("")
        assert not textproc.looks_incomplete("　 ")

    def test_multi_char_tail_detected(self):
        # 多字元的結尾也要抓到，不是只比最後一個字
        assert textproc.looks_incomplete("ほげふがけども")
        assert textproc.looks_incomplete("ほげふがのに")


class TestShouldRetranslate:
    """部分原文值不值得再送一次翻譯。成長量只算 confirmed，
    合併暫存的前綴不進帳——不然每合併一次就多一次請求。"""

    def test_growth_reaches_threshold(self):
        last = "f" * config.PARTIAL_MIN_CHARS
        assert textproc.should_retranslate(last + "b" * config.PARTIAL_GROWTH, last)

    def test_too_short_to_translate(self):
        # 開頭幾個字還沒出現動詞，翻了常猜錯方向
        assert not textproc.should_retranslate("b" * (config.PARTIAL_MIN_CHARS - 1), "")
        assert textproc.should_retranslate("b" * config.PARTIAL_MIN_CHARS, "")

    def test_growth_below_threshold(self):
        assert not textproc.should_retranslate("foob", "foo")

    def test_sentence_end_triggers_without_growth(self):
        # 句末標點代表這句到底了，不必等成長
        assert textproc.should_retranslate("foo。", "foo。")
        assert textproc.should_retranslate("foo?", "foo?")

    def test_empty_confirmed(self):
        assert not textproc.should_retranslate("", "foo")

    def test_negative_growth(self):
        # confirmed 比上次翻過的還短（緩衝重置後的第一輪），不該重翻
        assert not textproc.should_retranslate("foo", "foo, bar, baz")


# ─────────────────────────────────────────────────────────────
# LatestOnly：單槽信箱。守的是「定稿一出來，在途的部分譯文作廢」，
# 少了它，慢一步的部分結果會蓋掉已顯示的完整句，字幕往回跳。
# ─────────────────────────────────────────────────────────────
class TestLatestOnly:
    def test_take_returns_what_was_put(self):
        m = app.LatestOnly()
        m.put("foo")
        assert m.take(0.01) == (0, "foo")

    def test_only_latest_survives(self):
        m = app.LatestOnly()
        m.put("foo")
        m.put("bar")
        assert m.take(0.01) == (0, "bar")
        assert m.take(0.01) == (0, None)   # 單槽，取完就空

    def test_timeout_returns_none_with_current_gen(self):
        m = app.LatestOnly()
        m.bump()
        assert m.take(0.01) == (1, None)

    def test_bump_discards_pending_value(self):
        m = app.LatestOnly()
        m.put("過期的部分譯文")
        m.bump()
        assert m.take(0.01) == (1, None)

    def test_gen_lets_caller_detect_staleness(self):
        m = app.LatestOnly()
        m.put("foo")
        gen, value = m.take(0.01)
        m.bump()                           # 翻譯途中定稿了
        assert m.gen() != gen              # 呼叫端據此丟棄 value


# ─────────────────────────────────────────────────────────────
# _drain_last：部分結果會被後來的覆蓋，只有最後一筆有意義
# ─────────────────────────────────────────────────────────────
class TestDrainLast:
    def test_empty_queue(self):
        assert ui._drain_last(queue.Queue()) is None

    def test_keeps_only_last(self):
        q = queue.Queue()
        for v in ("a", "b", "c"):
            q.put(v)
        assert ui._drain_last(q) == "c"
        assert q.empty()


# ─────────────────────────────────────────────────────────────
# 注音簡寫：修正表內的修掉（可進 history），表外的照顯示但擋住傳播
# ─────────────────────────────────────────────────────────────
class TestBopomofo:
    def test_mapped_char_fixed_and_enters_history(self):
        out, is_clean = textproc.clean_translation("這個真ㄉ很便宜")
        assert out == "這個真的很便宜"
        assert is_clean is True

    def test_unmapped_char_shown_but_blocked_from_history(self):
        # 對映不確定的不亂猜，擋住它進 few-shot 就夠
        out, is_clean = textproc.clean_translation("那個ㄘ起來怪怪的")
        assert out == "那個ㄘ起來怪怪的"
        assert is_clean is False


# ─────────────────────────────────────────────────────────────
# split_prompt_phrases：切出來的片段拿去比對 Whisper 的 prompt 回吐
# ─────────────────────────────────────────────────────────────
class TestSplitPromptPhrases:
    def test_short_fragments_dropped(self):
        assert textproc.split_prompt_phrases("あい、うえお、かき") == ["うえお"]

    def test_empty_prompt(self):
        assert textproc.split_prompt_phrases("") == []

    def test_splits_on_mixed_punctuation_and_space(self):
        assert textproc.split_prompt_phrases("あいうえ。かきくけ さしすせ") == [
            "あいうえ", "かきくけ", "さしすせ"]


# ─────────────────────────────────────────────────────────────
# 真實詞彙表的不變式。TestApplyGlossary 用的是 fixture 換掉的假表，
# 所以永遠看不到 glossary_ja_zh.json，短 key 再吃一次長 key 結果的
# bug 就是這樣漏掉的。
# ─────────────────────────────────────────────────────────────
class TestRealGlossary:
    @pytest.fixture
    def real_glossary(self):
        path = os.path.join(config.ROOT, "glossary_ja_zh.json")
        if not os.path.exists(path):
            pytest.skip("本機詞彙表不在（不進 git）")
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def test_each_key_maps_to_its_own_value(self, real_glossary):
        saved = dict(textproc.GLOSSARY)
        textproc.GLOSSARY.clear()
        textproc.GLOSSARY.update(real_glossary)
        try:
            for key, value in real_glossary.items():
                assert textproc.apply_glossary(key) == value, f"{key} 被其他條目吃掉了"
        finally:
            textproc.GLOSSARY.clear()
            textproc.GLOSSARY.update(saved)


# ─────────────────────────────────────────────────────────────
# load_glossary：GLOSSARY_FILE 要到 main() 才設定，之前呼叫會靜默不載入
# ─────────────────────────────────────────────────────────────
class TestLoadGlossary:
    def test_unset_path_loads_nothing_silently(self):
        saved_path, saved = config.GLOSSARY_FILE, dict(textproc.GLOSSARY)
        config.GLOSSARY_FILE = ""
        textproc.GLOSSARY.clear()
        try:
            textproc.load_glossary()
            assert textproc.GLOSSARY == {}
        finally:
            config.GLOSSARY_FILE = saved_path
            textproc.GLOSSARY.clear()
            textproc.GLOSSARY.update(saved)


def test_to_target_keeps_zhi_in_shi_zhi_you():
    assert textproc.to_target("是不是只有週末才開") == "是不是只有週末才開"
    assert textproc.to_target("这是只猫") == "這是隻貓"


def test_to_target_keeps_yo_self_reference():
    assert textproc.to_target("余今天很開心，余要出門了") == "余今天很開心，余要出門了"
    assert textproc.to_target("剩下的内存") == "剩下的記憶體"   # 其他轉換照常


# ─────────────────────────────────────────────────────────────
# build_system_prompt：通用版內建，場景專用版放本機 system_prompt.txt
# ─────────────────────────────────────────────────────────────
class TestBuildSystemPrompt:
    def test_default_is_generic(self, monkeypatch, tmp_path):
        monkeypatch.setattr(llm, "SYSTEM_PROMPT_FILE", str(tmp_path / "none.txt"))
        p = llm.build_system_prompt("內容背景：雜談。", "")
        assert "1. 角色還原" in p
        assert "內容背景：雜談。" in p

    def test_local_file_overrides(self, monkeypatch, tmp_path):
        f = tmp_path / "system_prompt.txt"
        f.write_text("替{src}上{tgt}字幕，用{spoken}。{bg_note}{tone_note}\n", encoding="utf-8")
        monkeypatch.setattr(llm, "SYSTEM_PROMPT_FILE", str(f))
        monkeypatch.setattr(config, "src_lang", config.LANGUAGE_OPTIONS["src"][0])
        monkeypatch.setattr(config, "tgt_lang", config.LANGUAGE_OPTIONS["tgt"][0])
        p = llm.build_system_prompt("B", "T")
        assert p == f"替{config.src_lang['name']}上{config.tgt_lang['name']}字幕，用中文。BT"


class TestSrt:
    def test_time_format(self):
        assert textproc.srt_time(0) == "00:00:00,000"
        assert textproc.srt_time(3725.5) == "01:02:05,500"
        assert textproc.srt_time(-1) == "00:00:00,000"

    def test_bilingual_entry(self):
        assert textproc.srt_entry(3, 1.25, 4.0, "寒いですね", "好冷喔") == \
            "3\n00:00:01,250 --> 00:00:04,000\n好冷喔\n寒いですね\n\n"

    def test_source_only_when_no_translation(self):
        assert textproc.srt_entry(1, 0, 1, "えっ", "") == "1\n00:00:00,000 --> 00:00:01,000\nえっ\n\n"

    def test_print_result_writes_srt(self, tmp_path, monkeypatch):
        monkeypatch.setattr(config, "transcript_file", str(tmp_path / "2026-12-13 150000.txt"))
        monkeypatch.setattr(config, "TRANSCRIPT_DIR", str(tmp_path))
        monkeypatch.setattr(config, "transcript_start", 1000.0)
        monkeypatch.setattr(config, "srt_count", 0)
        monkeypatch.setattr(config, "log_file", "")
        monkeypatch.setattr(app.time, "time", lambda: 1003.0)
        app.print_result("寒いですね", "好冷喔", start=1001.0)
        app.print_result("えっ", "", start=1002.9)
        srt = (tmp_path / "2026-12-13 150000.srt").read_text(encoding="utf-8")
        assert srt == ("1\n00:00:01,000 --> 00:00:03,000\n好冷喔\n寒いですね\n\n"
                       "2\n00:00:02,900 --> 00:00:03,900\nえっ\n\n")


class TestGlossaryFiles:
    def test_default_and_named_paths(self, tmp_path):
        assert textproc.glossary_path(str(tmp_path), "ja", "zh").endswith("glossary_ja_zh.json")
        assert textproc.glossary_path(str(tmp_path), "ja", "zh", "動畫").endswith("glossary_ja_zh-動畫.json")

    def test_names_only_this_pair(self, tmp_path):
        for f in ("glossary_ja_zh.json", "glossary_ja_zh-遊戲.json", "glossary_ja_zh-動畫.json",
                  "glossary_en_zh-podcast.json", "glossary_ja_zh-x.txt"):
            (tmp_path / f).write_text("{}")
        assert textproc.glossary_names(str(tmp_path), "ja", "zh") == ["動畫", "遊戲"]
        assert textproc.glossary_names(str(tmp_path), "ko", "zh") == []

class TestGlossarySuggest:
    LOG = ("# llm=gemini/x\n\n# lang=ja_zh\n\n"
           "[12:00:01] 北海道の陸別町です\n          這裡是北海道的陸別町\n\n"
           "[12:00:05] + ダイヤモンドダスト\n          鑽石塵\n\n"
           "[12:00:09] 原文だけ\n\n")

    def test_log_pairs(self):
        assert textproc.log_pairs(self.LOG, "ja_zh") == [
            ("北海道の陸別町です", "這裡是北海道的陸別町"), ("ダイヤモンドダスト", "鑽石塵")]

    def test_log_other_pair_skipped(self):
        assert textproc.log_pairs(self.LOG, "en_zh") == []

    def test_log_without_lang_header_kept(self):
        assert len(textproc.log_pairs(self.LOG.replace("# lang=ja_zh", ""), "en_zh")) == 2

    def test_parse_suggestions(self):
        raw = "1. 陸別町 => 陸別町\n- 「ダイヤモンドダスト」 => 鑽石塵\n說明文字\n北海道 => 北海道\n陸別町 => 重複"
        assert textproc.parse_glossary_suggestions(raw, {"北海道": "北海道"}) == [
            ("陸別町", "陸別町"), ("ダイヤモンドダスト", "鑽石塵")]

    def test_parse_suggestions_drops_notes(self):
        raw = "ルー => 露娜（根據配對推斷）\nルキノ => 魯奇諾 (新)\nX => " + "很長的說明" * 10
        assert textproc.parse_glossary_suggestions(raw, {}) == [("ルー", "露娜"), ("ルキノ", "魯奇諾")]

class TestOpenAICompat:
    """模擬各家對參數的不同反應：被拒的參數要自動換掉，之後的請求直接用換好的。"""

    def _backend(self, reject):
        import httpx
        from openai import OpenAI
        sent = []

        def handler(req):
            body = json.loads(req.content)
            sent.append({k: body.get(k) for k in ("max_tokens", "max_completion_tokens", "reasoning_effort")})
            err = reject(body)
            if err:
                return httpx.Response(400, json={"error": {"message": err, "type": "invalid_request_error"}})
            return httpx.Response(200, json={
                "id": "x", "object": "chat.completion", "created": 0, "model": "m",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "好冷"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12}})
        b = llm.OpenAICompatBackend("http://fake/v1/", "k", "m")
        b.client = OpenAI(api_key="k", base_url="http://fake/v1/", max_retries=0,
                          http_client=httpx.Client(transport=httpx.MockTransport(handler)))
        return b, sent

    def test_new_openai_model(self):
        # 不收 max_tokens、也不支援 reasoning_effort=none（只到 minimal）
        def reject(body):
            if "max_tokens" in body:
                return "Unsupported parameter: 'max_tokens' is not supported with this model. Use 'max_completion_tokens' instead."
            if body.get("reasoning_effort") == "none":
                return "Unsupported value: 'reasoning_effort' does not support 'none' with this model."
        b, sent = self._backend(reject)
        assert b.chat("s", [{"role": "user", "content": "u"}])[0] == "好冷"
        n = len(sent)
        assert b.chat("s", [{"role": "user", "content": "u"}])[0] == "好冷"
        assert len(sent) == n + 1      # 第二句不再試錯
        assert sent[-1] == {"max_tokens": None, "max_completion_tokens": 512, "reasoning_effort": "minimal"}

    def test_service_without_reasoning_param(self):
        def reject(body):
            if "reasoning_effort" in body:
                return "Unrecognized request argument supplied: reasoning_effort"
        b, sent = self._backend(reject)
        assert b.chat("s", [{"role": "user", "content": "u"}])[0] == "好冷"
        assert sent[-1] == {"max_tokens": 512, "max_completion_tokens": None, "reasoning_effort": None}

    def test_other_errors_still_raise(self):
        from openai import BadRequestError
        b, _ = self._backend(lambda body: "Invalid model name")
        with pytest.raises(BadRequestError):
            b.chat("s", [{"role": "user", "content": "u"}])


class TestI18n:
    """介面文字：每個 t("…") 都要有英文和日文，佔位符一致；ui.py 不能有漏包 t() 的中文。"""

    @staticmethod
    def _keys():
        import ast
        import glob
        keys = set()
        for f in glob.glob(os.path.join(os.path.dirname(__file__), "simulsub", "*.py")):
            for n in ast.walk(ast.parse(open(f, encoding="utf-8").read())):
                if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "t" and n.args \
                        and isinstance(n.args[0], ast.Constant):
                    keys.add(n.args[0].value)
        keys |= {o["name"] for side in ("src", "tgt") for o in config.LANGUAGE_OPTIONS[side]}
        return keys

    def test_every_key_translated(self):
        from simulsub import i18n
        for table in (i18n.EN, i18n.JA):
            assert self._keys() - set(table) == set()

    def test_placeholders_match(self):
        import re
        from simulsub import i18n
        for table in (i18n.EN, i18n.JA):
            for k, v in table.items():
                assert set(re.findall(r"\{\w+\}", k)) == set(re.findall(r"\{\w+\}", v)), k

    def test_no_bare_chinese_in_ui(self):
        import glob
        import io
        import re
        import tokenize
        bare = []
        for path in sorted(glob.glob(os.path.join(os.path.dirname(__file__), "simulsub", "ui*.py"))):
            src = open(path, encoding="utf-8").read()
            toks = [x for x in tokenize.generate_tokens(io.StringIO(src).readline)
                    if x.type not in (tokenize.NL, tokenize.COMMENT)]
            for i, tok in enumerate(toks):
                if tok.type != tokenize.STRING or not re.search(r"[一-鿿]", tok.string):
                    continue
                if (i == 0 or toks[i - 1].type in (tokenize.INDENT, tokenize.DEDENT, tokenize.NEWLINE)) \
                        and toks[i + 1].type == tokenize.NEWLINE:
                    continue    # docstring
                if toks[i - 1].string == "(" and toks[i - 2].string == "t":
                    continue
                if toks[i - 1].type == tokenize.STRING:
                    continue    # 相鄰字串接起來的後半段
                bare.append((os.path.basename(path), tok.start[0], tok.string))
        # 允許的：介面語言選單裡各語言的自稱，以及詞彙表保留名稱「預設」的比對
        assert sorted(s for _, _, s in bare) == sorted(['"繁體中文"', '"日本語"', '"預設"']), bare

    def test_lookup(self):
        from simulsub import i18n
        try:
            i18n.LANG = "en"
            assert i18n.t("開始") == "Start"
            assert i18n.t("沒有翻譯的字") == "沒有翻譯的字"
            i18n.LANG = "zh"
            assert i18n.t("開始") == "開始"
        finally:
            i18n.LANG = "zh"


# ─────────────────────────────────────────────────────────────
# new_chat_lines：聊天室每秒拍一次，只把捲上來的新行送翻譯
# ─────────────────────────────────────────────────────────────
class TestNewChatLines:
    def test_first_capture_is_all_new(self):
        assert textproc.new_chat_lines([], ["foo", "bar"]) == ["foo", "bar"]

    def test_no_change(self):
        assert textproc.new_chat_lines(["foo", "bar", "baz"], ["foo", "bar", "baz"]) == []

    def test_append_without_scroll(self):
        assert textproc.new_chat_lines(["foo"], ["foo", "bar", "baz"]) == ["bar", "baz"]

    def test_scroll_by_one(self):
        assert textproc.new_chat_lines(["a1 foo", "a2 bar", "a3 baz"],
                                       ["a2 bar", "a3 baz", "a4 qux"]) == ["a4 qux"]

    def test_scroll_by_three(self):
        prev = ["a1 foo", "a2 bar", "a3 baz", "a4 qux", "a5 quux"]
        cur = ["a4 qux", "a5 quux", "a6 corge", "a7 grault", "a8 garply"]
        assert textproc.new_chat_lines(prev, cur) == ["a6 corge", "a7 grault", "a8 garply"]

    def test_ocr_jitter_still_matches(self):
        # 同一行兩次辨識：全形半形、空白、一兩個字不同
        prev = ["user1 ｆｏｏ bar baz", "user2 hello world again"]
        cur = ["user1 foo bar baz", "user2 hel1o world again", "user3 new message"]
        assert textproc.new_chat_lines(prev, cur) == ["user3 new message"]

    def test_one_garbled_line_in_overlap(self):
        # 拍到重繪到一半，重疊裡有一行認錯
        prev = ["a1 foo", "a2 bar", "a3 baz", "a4 qux", "a5 quux"]
        cur = ["a2 bar", "x9 ????", "a4 qux", "a5 quux", "a6 corge"]
        assert textproc.new_chat_lines(prev, cur) == ["a6 corge"]

    def test_no_alignment_keeps_only_unseen(self):
        prev = ["a1 foo", "a2 bar", "a3 baz"]
        cur = ["zz ???", "a3 baz", "yy !!!", "a4 qux"]
        assert textproc.new_chat_lines(prev, cur) == ["zz ???", "yy !!!", "a4 qux"]

    def test_scrolled_past_everything(self):
        assert textproc.new_chat_lines(["a1 foo", "a2 bar"], ["b1 baz", "b2 qux"]) == ["b1 baz", "b2 qux"]

    def test_empty_capture(self):
        assert textproc.new_chat_lines(["foo"], []) == []


class TestChatMessages:
    def test_split_name_and_join_wrapped_line(self):
        rows = ["き @foo_1 bar", "＠baz 1", "@qux-r2y long line", "continues here", "S @quux"]
        assert textproc.chat_messages(rows) == ["@foo_1\tbar", "@baz\t1", "@qux-r2y\tlong line continues here"]

    def test_leading_continuation_dropped(self):
        assert textproc.chat_messages(["tail of old", "@foo bar"]) == ["@foo\tbar"]

    def test_badge_read_as_symbol_splits_name(self):
        # 名稱後的會員徽章被認成 ②、（、（oa） 之類
        rows = ["@foo-r2y②bar baz", "@qux （ www", "@quux （oa） 1"]
        assert textproc.chat_messages(rows) == ["@foo-r2y\tbar baz", "@qux\twww", "@quux\t1"]

    def test_without_handles_unchanged(self):
        assert textproc.chat_messages(["foo: bar", "baz: qux"]) == ["foo: bar", "baz: qux"]


class TestTranslateChatText:
    class Fake:
        price_in = price_out = 0.0
        def __init__(self, reply):
            self.reply, self.sent = reply, None
        def chat(self, prompt, messages):
            self.sent = messages[0]["content"]
            return self.reply, 0, 0

    def test_names_not_sent_and_reattached(self, monkeypatch):
        monkeypatch.setattr(config, "tgt_lang", {"code": "en", "name": "English"})
        b = self.Fake("1. foo\n2. bar")
        assert llm.translate_chat_text(b, "@a\tx\ny") == "@a\tfoo\nbar"
        assert "@a" not in b.sent and "1. x" in b.sent

    def test_merged_lines_keep_names_by_number(self, monkeypatch):
        # 模型漏了一則、多吐一行沒編號的，其他還是對得回名稱
        monkeypatch.setattr(config, "tgt_lang", {"code": "en", "name": "English"})
        b = self.Fake("1. foo\n3. baz\nstray")
        assert llm.translate_chat_text(b, "@a\tx\n@b\ty\n@c\tz") == "@a\tfoo\n@c\tbaz\nstray"

    def test_garbage_number_only_is_skipped(self, monkeypatch):
        monkeypatch.setattr(config, "tgt_lang", {"code": "en", "name": "English"})
        assert llm.translate_chat_text(self.Fake("1. foo\n2.\n3. bar"), "@a\tx\n@b\t#?\n@c\ty") == "@a\tfoo\n@c\tbar"


class TestConcurrencyAndConfigFixes:
    def test_openai_compat_concurrent_degrade_no_index_error(self):
        import threading
        from types import SimpleNamespace
        from openai import BadRequestError
        import httpx

        b = llm.OpenAICompatBackend("http://localhost:9999/v1", "k", "m")
        barrier = threading.Barrier(6)
        errors = []

        def fake_create(**kwargs):
            if "reasoning_effort" in kwargs:
                resp = httpx.Response(400, request=httpx.Request("POST", "http://localhost"))
                raise BadRequestError("unsupported reasoning_effort", response=resp, body=None)
            msg = SimpleNamespace(content="ok")
            return SimpleNamespace(
                choices=[SimpleNamespace(message=msg)],
                usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1),
            )

        b.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create)))

        def run():
            try:
                barrier.wait(timeout=2)
                text, _, _ = b.chat("sys", [{"role": "user", "content": "hi"}])
                assert text == "ok"
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=run) for _ in range(6)]
        for t_ in threads:
            t_.start()
        for t_ in threads:
            t_.join(timeout=5)
        assert not errors
        assert b.reasoning == [None]

    def test_segmenter_snapshot_returns_copy(self):
        import numpy as np
        from simulsub.asr import Segmenter

        seg = Segmenter()
        seg.buffer.append(np.zeros(4, dtype=np.float32))
        snap = seg.snapshot()
        assert len(snap) == 1
        seg.buffer.clear()
        assert len(snap) == 1

    def test_load_config_invalid_json_warns(self, tmp_path, monkeypatch, capsys):
        bad = tmp_path / "config.json"
        bad.write_text("{broken json", encoding="utf-8")
        monkeypatch.setattr(config, "CONFIG_FILE", str(bad))
        assert config.load_config() == {}
        assert "[警告]" in capsys.readouterr().out

    def test_build_system_prompt_caches_by_mtime(self, tmp_path, monkeypatch):
        p = tmp_path / "system_prompt.txt"
        p.write_text("v1 {src}->{tgt} {spoken} {bg_note}{tone_note}", encoding="utf-8")
        monkeypatch.setattr(llm, "SYSTEM_PROMPT_FILE", str(p))
        monkeypatch.setattr(llm, "_prompt_cache", (None, ""))
        monkeypatch.setattr(config, "src_lang", {"code": "ja", "name": "日文"})
        monkeypatch.setattr(config, "tgt_lang", {"code": "zh", "name": "繁體中文"})

        out1 = llm.build_system_prompt("", "")
        assert out1.startswith("v1 日文->繁體中文")

        # mtime 未變時應命中快取，不再重開檔案
        p.write_text("v2 {src}->{tgt} {spoken} {bg_note}{tone_note}", encoding="utf-8")
        os.utime(p, (llm._prompt_cache[0], llm._prompt_cache[0]))
        out2 = llm.build_system_prompt("", "")
        assert out2.startswith("v1 ")

        # mtime 改變後應重新讀取
        new_mtime = llm._prompt_cache[0] + 10
        os.utime(p, (new_mtime, new_mtime))
        out3 = llm.build_system_prompt("", "")
        assert out3.startswith("v2 ")


class TestAppleSpeech:
    def test_parse_apple_speech_event(self):
        assert asr.parse_apple_speech_event('{"kind": "interim", "text": " こんにちは "}') == ("interim", "こんにちは")
        assert asr.parse_apple_speech_event('{"kind": "final", "text": "はい"}') == ("final", "はい")
        assert asr.parse_apple_speech_event('{"kind": "final", "text": "   "}') is None
        assert asr.parse_apple_speech_event('{"kind": "other", "text": "abc"}') is None
        assert asr.parse_apple_speech_event("not json") is None
        assert asr.parse_apple_speech_event("") is None

    def test_apple_speech_available_requires_macos26(self, monkeypatch):
        monkeypatch.setattr(asr.platform, "mac_ver", lambda: ("15.4.0", ("", "", ""), "arm64"))
        assert asr.apple_speech_available() is False
        monkeypatch.setattr(asr.platform, "mac_ver", lambda: ("", ("", "", ""), "arm64"))
        assert asr.apple_speech_available() is False


class TestSplitSentences:
    """太長的定稿依句末標點切段；碎句要併進鄰段，切完不能漏字或重複。"""

    LONG = [
        "全然雑談してないんだが。ことざって何?なんかスイカやってる時こんなテンションだよな。スイカのテンションになっちまったかもしれない。",
        "待って、違う、違う、違う、違う。花子、そう、いけるよ、君、いけない。まずいよ、それまずいよ、それまずいよ。頑張れ。それまずいからね。それいけないやつだよ。それだめだよ。",
        "猫ちゃんがね。たろうちゃん、はなちゃんと決まった時なんかめっちゃやっぱみんな喜んでて3人。わーみたいな。なんかライブ開催決まりましたみたいな。言ったらうぇーみたいな。やったーみたいな感じだったんだよ。",
        "うーん。なんだろう、この三人でライブやりたいよねみたいな。やりたいみたいな。できたらいいよねみたいな。言ってくれてて。で、なんか確かね、エキスポ、エキスポじゃない、フェス。フェスの楽屋とかでもやっぱこうやって会場に人が来てくれてで、そういう会場は大きい会場で、この三人もライブしたいよねみたいな。",
    ]

    def test_short_unchanged(self):
        text = "はい。そうですね。わかりました。"
        assert textproc.split_sentences(text) == [text]

    def test_long_without_sentence_end_unchanged(self):
        text = "なんかずっと話してるんだけど" * 4
        assert textproc.split_sentences(text) == [text]

    @pytest.mark.parametrize("text", LONG)
    def test_long_split_lossless(self, text):
        parts = textproc.split_sentences(text)
        assert len(parts) >= 2
        assert "".join(parts) == text
        assert all(len(p) >= 20 for p in parts)

    def test_short_tail_merged_back(self):
        # 第二段 59 字＋「ね。」超過 max_len，但沒超過寬限，所以併回而不是單獨成段
        first, second = "あ" * 30 + "。", "い" * 58 + "。"
        assert textproc.split_sentences(first + second + "ね。") == [first, second + "ね。"]
