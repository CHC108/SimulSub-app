<img src="images/icon.png" width="128" alt="SimulSub icon">

# SimulSub

[中文](README.md)｜English

**Real-time translated subtitles for any audio playing on a Mac.**

[Download the latest version](../../releases/latest)｜[Quick start](#quick-start)

Live streams, videos, online courses, and other foreign-language content often have no subtitles, or only subtitles in the original language. SimulSub captures system audio, transcribes and translates the speech in real time, and displays translated subtitles in a floating window, so foreign-language content from any app can be understood as it plays.

<img src="images/subtitles.webp" alt="SimulSub subtitle window">

**Subtitles appear before the speaker finishes the sentence** and update continuously as the speech continues.

SimulSub supports 11 source languages and 10 target languages and is optimized for Japanese to Traditional Chinese. The Full edition also offers a Local mode that requires no API key.

## Contents

[Requirements](#requirements)｜[Download](#download)｜[Install](#install)｜[Quick start](#quick-start)｜[API keys](#api-keys)｜[Pricing](#pricing)｜[Local mode](#local-mode)｜[Using SimulSub](#using-simulsub)｜[Updates](#updates)｜[Troubleshooting](#troubleshooting)｜[Data and privacy](#data-and-privacy)｜[Feedback](#feedback)｜[Terms of use](#terms-of-use)

## Requirements

- macOS 14 or later
- Apple Silicon: M1 or later; Intel-based Macs are not supported

## Download

The latest version is available on the [Releases](../../releases/latest) page. Two editions are provided:

| Edition | File | Description |
|---|---|---|
| Standard | `SimulSub.zip` | Cloud-based recognition and translation using API keys |
| Full | `SimulSub-Full.zip` | Everything in the Standard edition, plus [Local mode](#local-mode), which requires no API key; 32 GB of memory or more is recommended |

The Standard edition is recommended; download the Full edition only if Local mode is needed.

## Install

1. Unzip the downloaded file and move **SimulSub** to the **Applications** folder.
2. Open SimulSub. macOS blocks the application on first launch; close the dialog.
3. Open **System Settings** → **Privacy & Security**, scroll to the message regarding SimulSub, click **Open Anyway**, and confirm with your password.
4. Open SimulSub again and click **Open**. These steps may need to be repeated after installing a new version.

## Quick start

1. Obtain a Gemini API key as described in [API keys](#api-keys), and enter it in the **API key** tab of the setup window. To use SimulSub without an API key, configure [Local mode](#local-mode) instead.
2. In the **一般** tab, select the source and target languages. Under **收音**, select either all system audio or the specific application playing the audio, such as a web browser.
3. Click **開始**. On first use, macOS requests **Screen & System Audio Recording** permission; grant it to SimulSub and then relaunch the application. Only audio is captured; the screen is never recorded.

The default configuration is the recommended setup: `gemini-transcribe-live-1` via Gemini Live for recognition and `gemini-3.5-flash-lite` via Gemini for translation. This combination offers the best balance of translation quality, cost, and speed.

## API keys

<details>
<summary>Required keys</summary>

| Recognition | Translation | Required keys |
|---|---|---|
| **Gemini Live** | **Gemini** | **Gemini** |
| Gemini Live | Claude | Gemini + Claude |
| Whisper | Gemini | Gemini |
| Whisper | Claude | Claude |
| Whisper | Ollama | None |

The first row is the recommended setup and may be combined with the optional [free recognition key](#free-recognition-key). Whisper requires the Full edition, and Whisper combined with Ollama constitutes [Local mode](#local-mode). Recognition and translation are selected under **語音辨識** and **翻譯** in the **翻譯** tab.

</details>

### Gemini key

1. Open the [Google AI Studio API keys page](https://aistudio.google.com/apikey), which can also be opened with the **申請…** button next to the field, and sign in with a Google account. New users receive a default project and key after accepting the Terms of Service; otherwise, click **Create API key**. Accounts already using Google Cloud do not receive a project automatically and must first import one under **Dashboard** → **Projects** → **Import projects**.
2. Enable billing: on the API keys page, click **Set up billing** in the project's **Billing Tier** column, select or add a billing account, and prepay at least US$5. See [Pricing](#pricing) for model prices. The free tier's daily request limit is far below the volume that live subtitles require and will be exhausted quickly without billing. Prepaid credit expires after 12 months and is non-refundable.
3. Enter the key in the **Gemini** field of the **API key** tab.

### Free recognition key

Optional; applies to Gemini Live only. Create a second project in AI Studio without billing, create a key in that project, and enter it in the **免費辨識** field. Gemini Live recognition then uses this key at no charge, while translation continues to use the paid key. Note that Google may use audio sent through a free-tier project to improve its products.

### Claude key

Required only when Claude is selected for translation. Sign in to the [Claude Console](https://platform.claude.com/), open **API keys** → **Create key**, name the key, and copy it immediately, as the full key is displayed only once. Then enter it in the **Claude** field.

## Pricing

Usage is billed by Google or Anthropic directly to the user's account. The following are official prices as of December 2026, in US dollars per million tokens. For current prices, refer to the official [Gemini](https://aistudio.google.com/docs/pricing) and [Claude](https://platform.claude.com/docs/en/about-claude/pricing) pricing pages.

**Recognition**

| Model | Input | Output |
|---|---|---|
| `gemini-transcribe-live-1` | 2.50 | 15.00 |
| `whisper-large-v3-turbo` | Free | Free |

**Translation**

| Model | Input | Output |
|---|---|---|
| `gemini-3.5-flash-lite` | 0.30 | 2.50 |
| `gemini-2.5-flash-lite` | 0.10 | 0.40 |
| `gemini-3.1-flash-lite` | 0.25 | 1.50 |
| `gemini-3.8-flash` | 0.75 | 3.75 |
| `claude-haiku-5-5` | 0.10 | 0.50 |
| `claude-haiku-4-5` | 1.00 | 5.00 |
| `claude-sonnet-5-5` | 2.00 | 10.00 |
| Local models, see [Local mode](#local-mode) | Free | Free |

## Local mode

Available in the Full edition only. Both recognition and translation run locally, with no API key or usage charges, but a large amount of memory is required.

1. Install [Ollama](https://ollama.com/download) and keep it running.
2. Download a translation model in Terminal, for example `ollama pull qwen3.5:27b`.
3. In the **翻譯** tab of the setup window, set **語音辨識** to **本機（Whisper）** and **翻譯** to **本機（Ollama）**, then select the downloaded model under **模型**.

On first use of Whisper, SimulSub downloads a model of approximately 1.5 GB. The first sentence of each session is delayed while the models load.

**Use Qwen3.5 27B or an equivalent or more capable model**; smaller models produce inconsistent translations. Select a model according to the computer's memory.

<details>
<summary>Models by memory</summary>

| Memory | Model | Download size |
|---|---|---|
| 32 GB | `qwen3.5:27b`, `qwen3.8:27b` | 17–18 GB |
| 32–48 GB | `qwen3.5:35b-a3b`, faster, with approximately 3B parameters active per token | 22 GB |
| 64 GB | `qwen4:35b-a3b` | 36 GB |
| 128 GB | `qwen3.5:122b-a10b` | 81 GB |

</details>

## Using SimulSub

### Setup window

<img src="images/setup.png" width="470" alt="The 一般 tab of the setup window">

**一般** tab

- **來源語言** and **目標語言**: the language the speaker uses and the language the subtitles are translated into.
- **收音**: capture all system audio, or only the audio of a specific app. When a single app is selected, notification sounds and music from other apps are not mistaken for speech.
- **內容背景**: recommended. Describing the subject of the content improves translation accuracy. It is sent with every translation request, so longer text costs more; one or two sentences is recommended.
- **語氣描述** and **辨識提示**: optional; leaving them blank has little effect on translation.

| Field | Purpose | Example |
|---|---|---|
| 內容背景 | The subject of the content, written in the target language | A Japanese news program reporting on a cold wave in Hokkaido |
| 語氣描述 | The speaker's tone and speech habits, written in the target language | A news anchor using formal language |
| 辨識提示 | Names, places, and terms likely to appear, written in the source language and separated by `、` | 北海道、旭川、陸別町 |

**翻譯** tab

- **語音辨識**, **翻譯**, and **模型**: the services and model to use. See [API keys](#api-keys) for the keys each combination requires and [Pricing](#pricing) for prices.
- **前文句數**: the number of preceding sentences, with their translations, sent as reference when translating each sentence. The default is 3. More sentences keep names and terminology more consistent but increase the cost of each translation.
- **內容背景: 自動補上目前的話題**: when enabled, SimulSub periodically summarizes recent subtitles into one sentence and appends it to the 內容背景 from the **一般** tab, so translations keep up with changes in topic. **更新間隔** can be set to every 3, 5, or 10 minutes; an update is skipped when too few subtitles have appeared. Each update makes one additional call to the translation model.
- **詞彙表**: see [Glossary](#glossary).

**字幕** tab

- **即時顯示: 翻譯部分結果**: translates the recognized portion before the speaker finishes the sentence, updating the translation as speech continues. When disabled, the source text still appears in real time, but the translation appears only after the sentence ends, reducing the number of requests several times over.
- **原文: 顯示**: whether to show the source text above the translation.
- **字級** and **視窗寬度**: the size and width of the subtitles. Font size can also be adjusted with keyboard shortcuts in the subtitle window.
- **背景**: **黑色** gives the entire subtitle window a black background; with **透明**, only the text has a black backing, so empty areas do not obscure the screen.
- **自動隱藏**: fades out the subtitles when no new subtitles appear for the specified number of seconds.

### Subtitle window

Drag the subtitles to reposition them; the position, size, and font size are restored on the next launch. Errors such as translation failures or lost recognition connections are displayed in orange below the subtitles.

| Shortcut | Action |
|---|---|
| `Cmd++` / `Cmd+-` | Increase / decrease font size |

### Menu bar

While SimulSub is running, its icon <img src="images/menubar.png" height="18" alt="SimulSub icon"> appears in the menu bar at the top of the screen. Click it to access:
- **設定…**: change settings; the subtitles stop and the setup window reopens
- **打開字幕紀錄**: open the folder containing saved [transcripts](#transcripts)
- **結束 SimulSub**: quit the application; this option is also available by right-clicking the subtitles

### Glossary

The glossary fixes the translation of specific terms, such as names of people and places and other proper nouns. Each language pair has its own glossary. Open it with **編輯詞彙表…** in the **翻譯** tab, enter the source term under **原文** and the translation under **譯文**, and click **儲存**.

Before translation, SimulSub replaces glossary terms in the source text directly with the specified translations. The glossary can therefore also correct terms that recognition frequently gets wrong: enter the incorrect recognition result under **原文** and the correct translation under **譯文**.

| 原文 | 譯文 | Purpose |
|---|---|---|
| ダイヤモンドダスト | 鑽石塵 | Keep a term's translation consistent |
| りくべつちょう | 陸別町 | Correct a place name recognized as kana |

### Transcripts

The finalized source text and translation of each session are saved as a text file in `~/Documents/SimulSub 字幕紀錄/`. Files older than 14 days are deleted automatically; move any files to be kept to another location.

## Updates

When a new version is available, **有新版** appears in the bottom-left corner of the setup window; click it to open the download page. Download the same edition, unzip it, and replace SimulSub in the **Applications** folder. Existing keys and settings are preserved.

## Troubleshooting

### No subtitles appear after clicking 開始

- Make sure the video or audio is playing and that **收音** is set to the app playing the audio.
- Make sure **來源語言** matches the language the speaker is using.
- If permission was denied on first launch, allow SimulSub under **System Settings** → **Privacy & Security** → **Screen & System Audio Recording**, then relaunch the application.
- In Local mode, the Whisper model must download and load on first use; the subtitle window displays the current status.

### An orange message appears below the subtitles

| Message | Action |
|---|---|
| 翻譯失敗：API key 無效 | Check in the **API key** tab that the key is complete and has no extra spaces |
| 翻譯失敗：API key 沒有使用權限 | Gemini requires billing to be enabled; see [Gemini key](#gemini-key) |
| 翻譯失敗：超過 API 用量上限，或請求太頻繁 | Without billing, the free-tier limit is reached quickly; enable billing |
| 翻譯失敗：網路連線失敗 | Check the network connection |
| 辨識連線中斷，重新連線中… | SimulSub reconnects automatically; no action is needed |
| 辨識連線中斷，請重新開啟 SimulSub | Automatic reconnection failed; quit and relaunch SimulSub |

### Names or terms are translated incorrectly

- Describe the subject of the content in **內容背景**.
- Use the [glossary](#glossary) to fix translations or to correct terms that recognition frequently gets wrong.

### A sentence is split across two subtitles

Gemini Live switches to a new connection approximately every 10 minutes, and a sentence spoken during the switch is split in two. This is expected behavior.

### Reducing costs

- **Use Local mode:** the Full edition runs recognition and translation entirely locally, with no API charges. However, it requires a large amount of memory, and translation quality depends on the selected model. See [Local mode](#local-mode).
- **Use a free recognition key:** recognition runs on a project without billing and incurs no charges, while translation is billed as usual. However, audio sent through a free-tier project may be used by Google to improve its products. See [Free recognition key](#free-recognition-key) for setup.
- **Disable 翻譯部分結果:** disabling it in the **字幕** tab reduces the number of translation requests several times over. However, translations appear only after each sentence ends.
- **Lower 前文句數:** lowering it in the **翻譯** tab sends less text with each translation. However, names and terminology become harder to keep consistent.
- **Choose a lower-priced translation model:** see [Pricing](#pricing) for model prices. However, translation quality may decrease.

## Data and privacy

- **Local storage:** keys, settings, glossaries, and logs are stored in the `~/Library/Application Support/SimulSub/` folder. Keys are readable only by the current user account.
- **Transmitted data:** audio is sent only to the selected recognition service and text only to the selected translation service, directly from the computer to the user's own account with that service, without passing through any other server. In Local mode, all processing takes place locally.
- **Other connections:** SimulSub does not collect analytics or usage data. The only other connections are the update check, which retrieves the latest version number from GitHub, and, in the Full edition, the one-time Whisper model download.
- **Uninstallation:** delete SimulSub from the **Applications** folder. To also remove keys and settings, choose **Go** → **Go to Folder…** in Finder, enter the path above, and delete that folder.

## Feedback

Please report bugs and suggestions in [Issues](../../issues). Include the content being played, the settings in use, and a description of the problem; a screenshot of the subtitles is helpful.

## Terms of use

- SimulSub is free to use.
- It is provided "as is", without warranty of any kind.
- Use of third-party services such as Gemini and Claude is subject to their respective terms.
