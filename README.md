# 🎙️ Kokoro Local TTS WebUI

![Interface](Kokoro-TTS.png)

這是一套專為Kokoro TTS本機運作打造的繁體中文網頁操作介面（Gradio WebUI），完全本地運行於 MacBook Pro（Apple Silicon）via **MLX**。

由於 Kokoro 本身不支援語音克隆，我設計了加權聲線融合概念，嘗試打造新語音，Arthur為第一個測試語音（`am_arthur` = 50% Puck + 50% Fenrir）；為了營造舒緩敘事節奏，加入語速控制與精準 `[pause: x]` 靜音插入；並為了省去手動後製，加入自動化音訊管線——自動合併分段、混入演算法合成的免版稅環境音（細雨、壁爐柴火等），並套用自動淡入淡出。

使用模型：`mlx-community/Kokoro-82M-bf16`（Apache-2.0）

## ✨ 功能

- **💰 完全本地離線｜零訂閱零 API 成本：** 在 Apple Silicon Mac 上透過 MLX 本地推論，無需網路、無需任何雲端服務或付費額度，適合長時間反覆生成與調整。
- **🎭 混合新聲線（Voice Blending）：** 針對缺乏語音克隆的限制，以加權融合打造獨特虛擬 DJ 人設——`am_arthur`（50% `am_puck` + 50% `am_fenrir`），並提供多國多種內建聲線（美式/英式男聲女聲、中文、日文、法文、義大利文、西班牙文等）。
- **⏱️ 精準秒數停頓（`[pause: x]`）＋隔行停頓：** 在講稿任意位置寫入 `[pause:1.5]` 即可插入精準靜音；按 Enter 換行則套用可調整的預設隔行停頓，讓長篇敘事節奏完全可控。
- **🎛️ 語速控制：** 0.5x～2.0x 自由調整，適合敘事所需的緩慢、沉穩語氣。
- **🌧️ 自動化後製：** 自動合併分段語音、混入演算法合成的免版稅環境音（窗外細雨、溫暖壁爐柴火、復古黑膠底噪），支援上傳自訂輕音樂，並套用自動淡入／淡出，一鍵產出可直接使用的完整混音成品。
- **🔊 背景音音量微調：** 建議範圍 0.05～0.12，讓環境音襯托人聲而不搶戲。
- **✂️ 自動裁切靜音與前置緩衝：** 清理多餘靜音並在開頭結尾加入緩衝，提升成品自然度。

## 🚀 快速開始

> **需求：** Apple Silicon Mac（M1/M2/M3/M4 系列）、Python 3.10+

1. **建立虛擬環境並安裝依賴：**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U mlx-audio gradio soundfile scipy pydub huggingface_hub safetensors
```

2. **（選填）安裝中文／日文文字處理支援：**

```bash
pip install "misaki[zh]" "misaki[ja]"
```

3. **啟動工作台：**

```bash
python kokoro_studio.py
```

瀏覽器會自動開啟 Gradio 介面。首次使用會下載模型權重（約 300+ MB），之後即可完全離線運行。

### 使用提示

- 講稿中可直接寫入 `[pause:1.5]` 插入精準 1.5 秒停頓。
- 換行會套用「隔行停頓」滑桿設定的秒數。
- 選擇「使用下方上傳的自訂音樂檔」後，上傳自己的輕音樂即可作為背景。
- 生成完成後可直接在介面播放，或點擊下載箭頭儲存 WAV。

Demo:

https://github.com/user-attachments/assets/7e2832e1-b2e7-47b6-b3ba-2a2207e126c4


---

# 🎙️ Kokoro Local TTS WebUI

A Traditional Chinese Gradio WebUI built for running Kokoro TTS locally. It runs entirely on a MacBook Pro (Apple Silicon) via **MLX**.

Since Kokoro does not support voice cloning, I designed a weighted voice-blending concept to create new voices. Arthur is the first test voice (`am_arthur` = 50% Puck + 50% Fenrir). To achieve a soothing narrative pace, speech rate controls and precise `[pause: x]` silence insertion were added. To eliminate manual post-production, an automated audio pipeline was introduced that merges split segments, mixes in algorithmically synthesized royalty-free ambience (rain, fireplace, etc.), and applies automatic fade-in/out transitions.

Model: `mlx-community/Kokoro-82M-bf16` (Apache-2.0)

## ✨ Features

- **💰 Fully Local & Offline | Zero Subscription or API Costs:** Runs inference locally on Apple Silicon Mac via MLX. No internet required, no cloud services, and no paid quotas. Suitable for long sessions of iterative generation and fine-tuning.
- **🎭 Voice Blending for New Voices:** Addresses the lack of voice cloning by creating a unique virtual DJ persona through weighted blending — `am_arthur` (50% `am_puck` + 50% `am_fenrir`). Also includes a wide selection of built-in voices (American/British English, Chinese, Japanese, French, Italian, Spanish, etc.).
- **⏱️ Precise Pause Tags (`[pause: x]`) + Line-based Pauses:** Insert exact silence anywhere with `[pause:1.5]`. Pressing Enter applies a configurable default pause between lines for full control over narrative rhythm.
- **🎛️ Speech Rate Control:** Adjustable from 0.5x to 2.0x, suitable for the slow and steady delivery needed in narration.
- **🌧️ Automated Post-production:** Automatically merges segmented speech, mixes in algorithmically generated royalty-free ambience (window rain, warm fireplace crackle, vintage vinyl noise), supports custom light music upload, and applies automatic fade-in/out — delivering a ready-to-use mixed track in one click.
- **🔊 Background Volume Control:** Recommended range 0.05–0.12 so ambience supports the voice without competing with it.
- **✂️ Auto Silence Trimming & Padding:** Cleans excess silence and adds buffer at the start and end for more natural results.

## 🚀 Quick Start

> **Requirements:** Apple Silicon Mac (M1/M2/M3/M4 series), Python 3.10+

1. **Create a virtual environment and install dependencies:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U mlx-audio gradio soundfile scipy pydub huggingface_hub safetensors
```

2. **(Optional) Install Chinese/Japanese text processing support:**

```bash
pip install "misaki[zh]" "misaki[ja]"
```

3. **Launch the workbench:**

```bash
python kokoro_studio.py
```

The browser will open the Gradio interface automatically. The model weights (~300+ MB) are downloaded on first run; afterwards it works fully offline.

### Usage Tips

- Write `[pause:1.5]` anywhere in your script to insert exactly 1.5 seconds of silence.
- Line breaks apply the “pause between lines” slider value.
- Select “Use custom music below” and upload your own light music to use it as background.
- After generation, play the result directly in the UI or click the download arrow to save the WAV file.
