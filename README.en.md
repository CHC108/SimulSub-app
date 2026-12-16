<img src="images/icon.png" width="128" alt="SimulSub icon">

# SimulSub

[中文](README.md)｜English｜[日本語](README.ja.md)

**Real-time translated subtitles for any audio playing on a Mac.**

![macOS 14+](https://img.shields.io/badge/macOS-14%2B-000000?logo=apple) ![Apple Silicon](https://img.shields.io/badge/Apple%20Silicon-M1%2B-000000) [![Release](https://img.shields.io/github/v/release/CHC108/SimulSub-app?label=release)](https://github.com/CHC108/SimulSub-app/releases/latest)

[Download the latest version](../../releases/latest)｜[Quick start](#quick-start)｜[Website](https://chc108.github.io/SimulSub-app/)

Live streams, videos, online courses, and other foreign-language content often have no subtitles, or only subtitles in the original language. SimulSub captures system audio, transcribes and translates the speech in real time, and displays translated subtitles in a floating window, so foreign-language content from any app can be understood as it plays. No player plugins are required; it works directly with browsers and media players.

<img src="images/subtitles.webp" alt="SimulSub subtitle window">

**Subtitles appear before the speaker finishes the sentence** and update continuously as the speech continues.

SimulSub supports 11 source languages and 10 target languages and is optimized for Japanese to Traditional Chinese. The Full edition also offers a Local mode that requires no API key.

## Contents

[Requirements](#requirements)｜[Download](#download)｜[Install](#install)｜[Quick start](#quick-start)｜[API keys](#api-keys)｜[Pricing](#pricing)｜[Local mode](#local-mode)｜[Using SimulSub](#using-simulsub)｜[Updates](#updates)｜[Troubleshooting](#troubleshooting)｜[Data and privacy](#data-and-privacy)｜[Uninstall](#uninstall)｜[Feedback](#feedback)｜[Terms of use](#terms-of-use)｜[License](#license)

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

Installing with the command below is recommended; it skips the security confirmation on first launch.

### Install with a command

Open **Terminal**, paste the following command, and press Return:

```sh
curl -fsSL https://raw.githubusercontent.com/CHC108/SimulSub-app/main/install.sh | sh
```

For the Full edition, use:

```sh
curl -fsSL https://raw.githubusercontent.com/CHC108/SimulSub-app/main/install.sh | sh -s -- --full
```

The command downloads the latest version, verifies that it is signed by SimulSub, installs it in the **Applications** folder, and opens it. An existing version is moved to the Trash.

### Install manually

1. Unzip the downloaded file and move **SimulSub** to the **Applications** folder.
2. Open SimulSub. macOS blocks the application on first launch; close the dialog.
3. Open **System Settings** → **Privacy & Security**, scroll to the message regarding SimulSub, click **Open Anyway**, and confirm with your password.
4. Open SimulSub again and click **Open**. These steps may need to be repeated after installing a new version.

### Run from source

Requires macOS 14 or later, Apple Silicon, and Python 3.13.

```bash
git clone https://github.com/CHC108/SimulSub-app.git
cd SimulSub-app
pip install -r requirements.txt
python translator.py
```

The same setup window as the app opens. Keys, settings, glossaries, and logs are stored in the project folder instead of `~/Library/Application Support/SimulSub/`. The first time **Start** is clicked, macOS asks for **Screen & System Audio Recording** permission; allow it for the terminal used to run Python, then run SimulSub again.

To run the tests, install pytest with `pip install -r requirements-dev.txt`, then run `pytest`. Building the app is described at the top of `SimulSub.spec`.

#### Development settings

The following settings have no interface; add them directly to `config.json` in the project folder:

- `record_audio`: when `true`, saves the input audio as `rec_<time>.wav` in the same folder as that session's log. Only the 10 most recent recordings are kept.
- `replay_audio`: a file recorded with `record_audio`. It is played back in real time in place of live audio, so the same content can be re-run with a different model or prompt. Remove the setting to return to live audio.

When the project folder contains `system_prompt.txt`, it replaces the built-in translation prompt. The placeholders `{src}`, `{tgt}`, `{spoken}`, `{bg_note}`, and `{tone_note}` are available.

## Quick start

1. Obtain a Gemini API key as described in [API keys](#api-keys), and enter it in the **API key** tab of the setup window. To use SimulSub without an API key, configure [Local mode](#local-mode) instead.
2. In the **General** tab, select the source and target languages. Under **Audio from**, select either all system audio or the specific application playing the audio, such as a web browser.
3. Click **Start**. On first use, macOS requests **Screen & System Audio Recording** permission; grant it to SimulSub and then relaunch the application. Only audio is captured; the screen is never recorded.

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
| Gemini Live | OpenAI-compatible | Gemini + that service's key |

The first row is the recommended setup and may be combined with the optional [free recognition key](#free-recognition-key). Whisper requires the Full edition, and Whisper combined with Ollama constitutes [Local mode](#local-mode). On macOS 26 or later, **Local (Apple Speech)** is also available: it uses the speech recognition built into macOS on the computer, requires no key, and is free; the keys required for translation are the same as with Whisper. Recognition and translation are selected under **Speech recognition** and **Translation** in the **Translation** tab.

</details>

### Gemini key

1. Open the [Google AI Studio API keys page](https://aistudio.google.com/apikey), which can also be opened with the **Get Key…** button next to the field, and sign in with a Google account. New users receive a default project and key after accepting the Terms of Service; otherwise, click **Create API key**. Accounts already using Google Cloud do not receive a project automatically and must first import one under **Dashboard** → **Projects** → **Import projects**.
2. Enable billing: on the API keys page, click **Set up billing** in the project's **Billing Tier** column, select or add a billing account, and prepay at least US$5. See [Pricing](#pricing) for model prices. The free tier's daily request limit is far below the volume that live subtitles require and will be exhausted quickly without billing. Prepaid credit expires after 12 months and is non-refundable.
3. Enter the key in the **Gemini** field of the **API key** tab.

### Free recognition key

Optional; applies to Gemini Live only. Create a second project in AI Studio without billing, create a key in that project, and enter it in the **Free recognition** field. Gemini Live recognition then uses this key at no charge, while translation continues to use the paid key. Note that Google may use audio sent through a free-tier project to improve its products.

### Claude key

Required only when Claude is selected for translation. Sign in to the [Claude Console](https://platform.claude.com/), open **API keys** → **Create key**, name the key, and copy it immediately, as the full key is displayed only once. Then enter it in the **Claude** field.

### OpenAI-compatible API

Translation can also use any service that provides an OpenAI-compatible API, including cloud services and local programs such as LM Studio.

1. In the **Translation** tab, set **Translation** to **OpenAI-compatible**, select **Other…** under **Model**, and enter the model name provided by the service.
2. Obtain the API URL and key from the service, and enter them in the **Compatible API** and **Compatible key** fields of the **API key** tab. These fields appear only after **OpenAI-compatible** is selected. Local programs usually do not require a key, and the field may be left blank.

| Service | API URL |
|---|---|
| OpenAI | `https://api.openai.com/v1` |
| DeepSeek | `https://api.deepseek.com` |
| OpenRouter | `https://openrouter.ai/api/v1` |
| LM Studio | `http://localhost:1234/v1` |

The translation instructions are tuned for Gemini and Claude, so translation quality may differ with other models. Reasoning models reason before producing a translation; SimulSub requests that reasoning be disabled, but some services do not support this, which causes noticeable subtitle delays. Models without reasoning are recommended.

## Pricing

Usage is billed by each service directly to the user's account. The following are official prices as of December 2026, in US dollars per million tokens. For current prices, refer to the official [Gemini](https://aistudio.google.com/docs/pricing) and [Claude](https://platform.claude.com/docs/en/about-claude/pricing) pricing pages.

**Recognition**

| Model | Input | Output |
|---|---|---|
| `gemini-transcribe-live-1` | 2.50 | 15.00 |
| `whisper-large-v3-turbo` | Free | Free |
| Apple Speech | Free | Free |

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
| [OpenAI-compatible API](#openai-compatible-api) | Varies by service | Varies by service |

## Local mode

Available in the Full edition only. Both recognition and translation run locally, with no API key or usage charges, but a large amount of memory is required.

1. Install [Ollama](https://ollama.com/download) and keep it running.
2. Download a translation model in Terminal, for example `ollama pull qwen3.5:27b`.
3. In the **Translation** tab of the setup window, set **Speech recognition** to **Local (Whisper)** and **Translation** to **Local (Ollama)**, then select the downloaded model under **Model**.

On first use of Whisper, SimulSub downloads a model of approximately 1.5 GB. The first sentence of each session is delayed while the models load.

**For general-purpose models, use Qwen3.5 27B or an equivalent or more capable model**; smaller general-purpose models produce inconsistent translations. Smaller models specialized for particular languages may also be used. Select a model according to the computer's memory.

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

<img src="images/en/setup.png" width="612" alt="The General tab of the setup window">

**General** tab

- **Source language** and **Target language**: the language the speaker uses and the language the subtitles are translated into.
- **Audio from**: capture all system audio, or only the audio of a specific app. When a single app is selected, notification sounds and music from other apps are not mistaken for speech.
- **Scene**: saves the source and target languages, context, speaking style, recognition hints, multi-speaker mode, and glossary as a set. Name it with **New…** to switch everything at once from the menu. When a scene is selected and its fields are changed, clicking **Start** saves the changes back to that scene.
- **Fill from Title…**: enter the title of a video or course, and the selected translation model suggests the context, speaking style, and recognition hints and fills in the fields. Fields the model cannot determine keep their current content. Each request makes one call to the translation model.
- **Context**: recommended. Describing the subject of the content improves translation accuracy. It is sent with every translation request, so longer text costs more; one or two sentences is recommended.
- **Speaking style** and **Recognition hints**: optional; leaving them blank has little effect on translation.

| Field | Purpose | Example |
|---|---|---|
| Context | The subject of the content, written in the target language | A Japanese news program reporting on a cold wave in Hokkaido |
| Speaking style | The speaker's tone and speech habits, written in the target language | A news anchor using formal language |
| Recognition hints | Names, places, and terms likely to appear, written in the source language and separated by `、` | 北海道、旭川、陸別町 |

- **Multi-speaker**: for content where several people take turns speaking, such as collaboration streams and panel discussions. When checked, the subtitles keep at least the 2 previous lines, the wait for an unfinished sentence is shortened from 6 seconds to 1.5 seconds, 5 previous lines are sent with each translation, and the translation model is told to switch tone with each speaker. Sending more previous lines slightly increases the cost of each translation.
- **Appearance**: the setup window follows the system's light or dark appearance by default, or can always use **Light** or **Dark**.
- **Language**: the language of the setup window, menus, and messages. It follows the system language by default and can be set to 繁體中文, English, or 日本語.

**Translation** tab

<img src="images/en/translate.png" width="612" alt="The Translation tab of the setup window">

- **Speech recognition**, **Translation**, and **Model**: the services and model to use. See [API keys](#api-keys) for the keys each combination requires and [Pricing](#pricing) for prices.
- **Previous lines**: the number of preceding sentences, with their translations, sent as reference when translating each sentence. The default is 3. More sentences keep names and terminology more consistent but increase the cost of each translation.
- **Context: Automatically add the current topic**: when enabled, SimulSub periodically summarizes recent subtitles into one sentence and appends it to the Context from the **General** tab, so translations keep up with changes in topic. **Update every** can be set to every 3, 5, or 10 minutes; an update is skipped when too few subtitles have appeared. Each update makes one additional call to the translation model.
- **Glossary**: see [Glossary](#glossary).

**Subtitles** tab

<img src="images/en/subtitle.png" width="612" alt="The Subtitles tab of the setup window">

- **Live display: Translate partial results**: translates the recognized portion before the speaker finishes the sentence, updating the translation as speech continues. When disabled, the source text still appears in real time, but the translation appears only after the sentence ends, reducing translation costs several times over.
- **Source text: Show**: whether to show the source text above the translation.
- **Previous line: Show**: when the next sentence starts, the previous one moves up and stays in a dimmer color, so it can still be read when the speaker talks quickly. The menu next to it keeps 1 to 3 lines. When unchecked, only one sentence is shown at a time.
- **Text size** and **Window width**: the size and width of the subtitles. Font size can also be adjusted with keyboard shortcuts in the subtitle window.
- **Font**: the typeface of the subtitles. Only Chinese and Japanese fonts installed on the Mac are listed, such as rounded, handwritten, and Kai styles.
- **Background**: the default, **Text backing**, places a rounded colored backing behind the text; the menu on the right selects the color: black by default, or dark gray, dark blue, dark green, dark red, or dark purple. **Outline** uses no backing and sets off white text with a black outline, as in ordinary video subtitles, covering the least of the screen. With either option, empty areas do not obscure the screen.
- **Auto-hide**: fades out the subtitles when no new subtitles appear for the specified number of seconds.
- **Lock**: when checked, clicks on the subtitles pass through to the screen behind them. While locked, the subtitles cannot be dragged; the lock can be released from the [menu bar](#menu-bar).
- **Recording**: when **Hide subtitles in screen recordings and screenshots** is checked, the subtitles do not appear in screen recordings or screenshots, while remaining visible on screen.

### Subtitle window

Drag the subtitles to reposition them; the position, size, and font size are restored on the next launch. Errors such as translation failures or lost recognition connections are displayed in orange below the subtitles.

| Shortcut | Action |
|---|---|
| `Cmd++` / `Cmd+-` | Increase / decrease font size |

### Menu bar

While SimulSub is running, its icon <img src="images/menubar.png" height="18" alt="SimulSub icon"> appears in the menu bar at the top of the screen. Click it to access:
- **Translate Text on Screen…**: select text on the screen and translate it; see [Screen text translation](#screen-text-translation)
- **Translate Live Chat…**: keep translating new messages in a live chat; see [Live chat translation](#live-chat-translation)
- Session usage: the number of translation calls since launch and the estimated cost. Only the number of calls is shown for services priced at 0
- **Pause Translation**: when checked, the subtitles show only the source text and no translation requests are sent; speech recognition continues. Shortcut: `Control+Option+P`
- **Hide Subtitle Window**: hide the subtitles temporarily; choose it again to show them. Shortcut: `Control+Option+H`
- **Lock Subtitle Window**: when checked, clicks on the subtitles pass through to the screen behind them, such as a video's playback controls. While locked, the subtitles cannot be dragged, right-clicked, or resized; uncheck the item to restore these. Shortcut: `Control+Option+L`
- **Settings…**: change settings; the subtitles stop and the setup window reopens
- **Open Subtitle History**: open the folder containing saved [transcripts](#transcripts)
- **Quit SimulSub**: quit the application; this option is also available by right-clicking the subtitles

### Screen text translation

While subtitles are running, text on the screen can also be translated, such as text in games, images, or on-screen captions in videos. Press `Control+Option+T`, or choose **Translate Text on Screen…** from the menu bar, then drag to select the area to translate; press `Esc` to cancel. SimulSub reads the text in the area using the text recognition built into macOS, according to the **Source language**, and translates it with the current translation model and glossary. The result appears in a floating window; click **Copy Translation** to copy it.

### Live chat translation

While subtitles are running, messages in a live chat can be translated continuously. Choose **Translate Live Chat…** from the menu bar, then drag to select the chat area; press `Esc` to cancel. Every second, SimulSub reads the text in the area using the text recognition built into macOS and translates new messages with the current translation model, glossary, and **Context**. The translations appear with the senders' names in a window next to the chat; this window does not appear in screen recordings or screenshots. Both the YouTube **@name** format and the **name: message** format used by Twitch and other platforms are recognized. Do not move the chat after selecting it. Choose **Translate Live Chat…** again to stop.

### Glossary

The glossary fixes the translation of specific terms, such as names of people and places and other proper nouns. Multiple glossaries can be created for each language pair, for example one per type of stream or topic; translation uses the one selected in the **Glossary** menu of the **Translation** tab.

- **Edit…**: open the selected glossary, enter the source term under **Source** and the translation under **Translation**, and click **Save**.
- **New…**: create a new glossary as a copy of the selected one.
- Glossaries created by the user can be renamed or deleted with **Rename…** and **Delete Glossary…** in the top-right corner of the editor; deleted glossaries are moved to the Trash. The **Default** glossary cannot be renamed or deleted.

<img src="images/en/glossary.png" width="412" alt="The glossary editor">

Before translation, SimulSub replaces glossary terms in the source text directly with the specified translations. The glossary can therefore also correct terms that recognition frequently gets wrong: enter the incorrect recognition result under **Source** and the correct translation under **Translation**.

| Source | Translation | Purpose |
|---|---|---|
| ダイヤモンドダスト | 鑽石塵 | Keep a term's translation consistent |
| りくべつちょう | 陸別町 | Correct a place name recognized as kana |

**Suggest from History…** in the editor sends the 100 most recent subtitles for the same language pair to the selected translation model, which looks for names and proper nouns worth adding; check the suggestions to add them. Each suggestion request makes one call to the translation model.

**Review Recent History…** next to **Glossary** in the **Translation** tab sends the 100 most recent subtitles for the same language pair, the current glossary, and the context to the selected translation model. It lists terms worth adding, likely mistranslations or inconsistencies, and a summary that can be added to the context. Checked terms can be added to the glossary, and the summary can be appended to the context. Each review makes one call to the translation model.

### Transcripts

The finalized source text and translation of each session are saved as a text file, together with an SRT subtitle file of the same name, in `~/Documents/SimulSub 字幕紀錄/`. On quit, the number of calls and the estimated cost for the session are appended to the end of the text file. The SRT file contains bilingual subtitles with the translation above the source text, timed from when **Start** is clicked; it can be loaded in a media player alongside a recording started at the same time. Files older than 14 days are deleted automatically; move any files to be kept to another location.

## Updates

When a new version is available, **Version x.y.z is available** appears in the bottom-left corner of the setup window. Click it and then **Update**; SimulSub downloads the same edition, replaces itself, and reopens. Existing keys and settings are preserved.

Versions 0.1.1 and earlier do not include this feature; run the [install command](#install-with-a-command) again, or download the same edition from [Releases](../../releases/latest), unzip it, and replace SimulSub in the **Applications** folder. When an automatic update is not possible, for example when SimulSub is not in a writable folder, clicking the notice opens the download page instead.

## Troubleshooting

### No subtitles appear after clicking Start

- Make sure the video or audio is playing and that **Audio from** is set to the app playing the audio.
- Make sure **Source language** matches the language the speaker is using.
- If permission was denied on first launch, allow SimulSub under **System Settings** → **Privacy & Security** → **Screen & System Audio Recording**, then relaunch the application.
- In Local mode, the Whisper model must download and load on first use; the subtitle window displays the current status.

### An orange message appears below the subtitles

| Message | Action |
|---|---|
| Translation failed: Invalid API key | Check in the **API key** tab that the key is complete and has no extra spaces |
| Translation failed: The API key doesn't have access | Gemini requires billing to be enabled; see [Gemini key](#gemini-key) |
| Translation failed: API usage limit exceeded, or too many requests | Without billing, the free-tier limit is reached quickly; enable billing |
| Translation failed: Network connection failed | Check the network connection |
| Recognition disconnected. Reconnecting… | SimulSub reconnects automatically; no action is needed |
| Recognition disconnected. Please reopen SimulSub. | Automatic reconnection failed; quit and relaunch SimulSub |

### Names or terms are translated incorrectly

- Describe the subject of the content in **Context**.
- Use the [glossary](#glossary) to fix translations or to correct terms that recognition frequently gets wrong.

### Reducing costs

- **Use Local mode:** the Full edition runs recognition and translation entirely locally, with no API charges. However, it requires a large amount of memory, and translation quality depends on the selected model. See [Local mode](#local-mode).
- **Use a free recognition key:** recognition runs on a project without billing and incurs no charges, while translation is billed as usual. However, audio sent through a free-tier project may be used by Google to improve its products. See [Free recognition key](#free-recognition-key) for setup.
- **Disable Translate partial results:** disabling it in the **Subtitles** tab reduces translation costs several times over. However, translations appear only after each sentence ends.
- **Lower Previous lines:** lowering it in the **Translation** tab sends less text with each translation. However, names and terminology become harder to keep consistent.
- **Choose a lower-priced translation model:** see [Pricing](#pricing) for model prices. However, translation quality may decrease.

## Data and privacy

SimulSub does not collect analytics and sends no data to the developer.

### Data sent outside the computer

Connections are made only when the corresponding feature is used, directly from the computer to the user's own account with that service, without passing through any other server:

- **Speech recognition:** with Gemini Live, system audio and the **Recognition hints** words are sent to Google.
- **Translation:** the recognized text, the preceding lines with their translations, and the **Context** and **Speaking style** fields are sent to the selected translation service. With automatic context enabled, recent subtitles and the glossary translations are also sent periodically to generate the current topic.
- **Screen text translation:** the text recognized in the selected area is sent to the selected translation service. The screenshot itself is processed only on the computer and is not sent.
- **Glossary suggestions:** recent subtitles and the current glossary are sent to the selected translation service.
- **Review Recent History:** recent subtitles, the current glossary, and the context are sent to the selected translation service.
- **Fill from Title:** the entered title is sent to the selected translation service.
- **Update check:** opening the setup window retrieves the latest version number from GitHub; clicking **Update** downloads the new version from GitHub.
- **Model download:** the first time Whisper is used in the Full edition, the model is downloaded from Hugging Face.
- **Local mode:** recognition and translation take place entirely on the computer, and nothing is sent out.
- **Apple Speech:** audio is recognized on the computer and is not sent out.

### Data stored on the computer

- **Keys, settings, glossaries, and logs:** stored in the `~/Library/Application Support/SimulSub/` folder. Keys are readable only by the current user account.
- **Transcripts:** stored in the `SimulSub 字幕紀錄` folder in **Documents**.
- **Whisper model:** the model downloaded by the Full edition is stored in the `~/.cache/huggingface/hub/` folder.

## Uninstall

1. Quit SimulSub and delete it from the **Applications** folder.
2. To also remove keys and settings, choose **Go** → **Go to Folder…** in Finder, enter `~/Library/Application Support/SimulSub`, and delete that folder.
3. If the transcripts are no longer needed, delete the `SimulSub 字幕紀錄` folder in **Documents**.
4. If Local mode in the Full edition has been used, go to `~/.cache/huggingface/hub` the same way and delete the folders whose names contain `whisper` to free about 1.5 GB.

## Feedback

Please report bugs and suggestions in [Issues](../../issues). Include the content being played, the settings in use, and a description of the problem; a screenshot of the subtitles is helpful.

## Terms of use

- SimulSub is free to use.
- It is provided "as is", without warranty of any kind.
- Use of third-party services such as Gemini and Claude is subject to their respective terms.

## License

SimulSub is released under the [GPL-3.0](LICENSE) license.
