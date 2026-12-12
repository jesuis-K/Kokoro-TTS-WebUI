import sys
import gradio as gr
import subprocess
import os
import glob
import re
import numpy as np
import soundfile as sf
from scipy.signal import butter, lfilter

def ensure_arthur_voice():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    custom_dir = os.path.join(script_dir, "custom_voices")
    os.makedirs(custom_dir, exist_ok=True)
    arthur_path = os.path.join(custom_dir, "am_arthur.safetensors")
    if os.path.exists(arthur_path):
        return arthur_path
    try:
        from huggingface_hub import hf_hub_download
        from safetensors.numpy import load_file, save_file
        puck_file = hf_hub_download(repo_id="mlx-community/Kokoro-82M-bf16", filename="voices/am_puck.safetensors")
        fenrir_file = hf_hub_download(repo_id="mlx-community/Kokoro-82M-bf16", filename="voices/am_fenrir.safetensors")
        puck_tensors = load_file(puck_file)
        fenrir_tensors = load_file(fenrir_file)
        blended = {k: (puck_tensors[k] * 0.5 + fenrir_tensors[k] * 0.5) for k in puck_tensors}
        save_file(blended, arthur_path)
        return arthur_path
    except Exception:
        return None

def trim_silence(audio, threshold=0.005):
    non_silent = np.where(np.abs(audio) > threshold)[0]
    if len(non_silent) == 0:
        return audio
    start = max(0, non_silent[0] - 480)
    end = min(len(audio), non_silent[-1] + 480)
    return audio[start:end]

def generate_builtin_ambience(amb_type, length, sr=24000):
    rng = np.random.default_rng(42)
    white = rng.standard_normal(length).astype(np.float32)
    if amb_type == "🌧️ 窗外細雨聲":
        b, a = butter(2, 1200 / (sr / 2), btype='low')
        rain = lfilter(b, a, white)
        return rain / (np.max(np.abs(rain)) + 1e-6)
    elif amb_type == "🔥 溫暖壁爐柴火聲":
        b, a = butter(2, 400 / (sr / 2), btype='low')
        rumble = lfilter(b, a, white)
        rumble = rumble / (np.max(np.abs(rumble)) + 1e-6) * 0.6
        crackles = np.zeros(length, dtype=np.float32)
        num_crackles = int(length / sr * 3.5)
        positions = rng.integers(0, max(1, length - 200), size=num_crackles)
        for pos in positions:
            crackles[pos:pos+80] += rng.uniform(-0.8, 0.8) * np.exp(-np.arange(80)/15.0)
        mix = rumble + crackles
        return mix / (np.max(np.abs(mix)) + 1e-6)
    elif amb_type == "📻 復古黑膠唱片底噪":
        b, a = butter(1, 800 / (sr / 2), btype='low')
        hiss = lfilter(b, a, white) * 0.3
        ticks = np.zeros(length, dtype=np.float32)
        num_ticks = int(length / sr * 6)
        positions = rng.integers(0, max(1, length - 20), size=num_ticks)
        for pos in positions:
            ticks[pos] = rng.uniform(-0.6, 0.6)
        mix = hiss + ticks
        return mix / (np.max(np.abs(mix)) + 1e-6)
    return np.zeros(length, dtype=np.float32)

def load_custom_bgm(bgm_path, target_length, target_sr=24000):
    from pydub import AudioSegment
    seg = AudioSegment.from_file(bgm_path)
    seg = seg.set_frame_rate(target_sr).set_channels(1)
    samples = np.array(seg.get_array_of_samples(), dtype=np.float32)
    samples = samples / (np.max(np.abs(samples)) + 1e-6)
    if len(samples) < target_length:
        repeats = int(np.ceil(target_length / len(samples)))
        samples = np.tile(samples, repeats)
    return samples[:target_length]

def run_ui(text, voice_label, speed, pause_sec, bg_choice, custom_bgm, bg_volume):
    if not text.strip():
        return None, "請先輸入文字"
    voice = voice_label.split(" ")[0]
    lang = voice[0]
    if voice == "am_arthur":
        arthur_file = ensure_arthur_voice()
        voice_arg = arthur_file if arthur_file else "am_puck"
    else:
        voice_arg = voice
    raw_lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not raw_lines:
        return None, "找不到可朗讀的文字"
    segments = []
    pauses_after = []
    for line_idx, line in enumerate(raw_lines):
        parts = re.split(r'(\[pause:\d+(?:\.\d+)?\])', line, flags=re.IGNORECASE)
        for part in parts:
            part = part.strip()
            if not part:
                continue
            match = re.match(r'^\[pause:(\d+(?:\.\d+)?)\]$', part, flags=re.IGNORECASE)
            if match:
                sec = float(match.group(1))
                if pauses_after:
                    pauses_after[-1] = sec
                else:
                    segments.append("")
                    pauses_after.append(sec)
            else:
                segments.append(part)
                pauses_after.append(0.0)
        if line_idx < len(raw_lines) - 1 and pauses_after and pauses_after[-1] == 0.0:
            pauses_after[-1] = float(pause_sec)
    tts_indices = [idx for idx, seg in enumerate(segments) if seg != ""]
    if not tts_indices:
        return None, "找不到可朗讀的文字"
    clean_text = "\n".join([segments[idx] for idx in tts_indices])
    for f in glob.glob("web_output*.wav"):
        os.remove(f)
    if os.path.exists("final_merged.wav"):
        os.remove("final_merged.wav")
    cmd = [
        sys.executable,
        "-m", "mlx_audio.tts.generate",
        "--model", "mlx-community/Kokoro-82M-bf16",
        "--text", clean_text,
        "--voice", voice_arg,
        "--lang_code", lang,
        "--speed", str(speed),
        "--file_prefix", "web_output"
    ]
    subprocess.run(cmd, check=True)
    files = sorted(glob.glob("web_output*.wav"))
    if not files:
        return None, "生成失敗，請檢查文字內容"
    audio_list = []
    sr = 24000
    lead_pad = np.zeros(int(sr * 2.0), dtype=np.float32)
    audio_list.append(lead_pad)
    file_cursor = 0
    for seg_idx, seg_text in enumerate(segments):
        if seg_text != "" and file_cursor < len(files):
            data, sr = sf.read(files[file_cursor])
            data = trim_silence(data)
            audio_list.append(data)
            file_cursor += 1
        wait_sec = pauses_after[seg_idx]
        if wait_sec > 0:
            audio_list.append(np.zeros(int(sr * wait_sec), dtype=np.float32))
    audio_list.append(lead_pad)
    voice_track = np.concatenate(audio_list)
    total_len = len(voice_track)
    bg_status = "無背景音"
    if bg_choice != "🔇 無背景音 (純人聲)":
        if bg_choice == "🎵 使用下方上傳的自訂音樂檔":
            if custom_bgm is not None:
                bg_track = load_custom_bgm(custom_bgm, total_len, sr)
                bg_status = f"自訂音樂 (音量 {int(bg_volume*100)}%)"
            else:
                bg_track = np.zeros(total_len, dtype=np.float32)
                bg_status = "未上傳音樂檔，已輸出純人聲"
        else:
            bg_track = generate_builtin_ambience(bg_choice, total_len, sr)
            bg_status = f"{bg_choice} (音量 {int(bg_volume*100)}%)"
        fade_len = min(int(sr * 2.0), total_len // 2)
        bg_track[:fade_len] *= np.linspace(0, 1, fade_len)
        bg_track[-fade_len:] *= np.linspace(1, 0, fade_len)
        final_audio = voice_track + (bg_track * float(bg_volume))
        max_val = np.max(np.abs(final_audio))
        if max_val > 0.98:
            final_audio = final_audio / max_val * 0.98
    else:
        final_audio = voice_track
    merged_path = "final_merged.wav"
    sf.write(merged_path, final_audio, sr)
    status = f"✅ 聲線 {voice} (語言: {lang})｜共 {len(files)} 段語音，預設隔行停頓 {pause_sec} 秒（支援 [pause:秒數]）｜背景：{bg_status}"
    return merged_path, status

voices = [
    "am_arthur (🇺🇸 專屬混血聲線 - Puck+Fenrir 50%融合)",
    "am_puck (🇺🇸 美式男聲 - 輕鬆自然不死板)",
    "am_eric (🇺🇸 美式男聲 - 溫柔氣息感)",
    "am_liam (🇺🇸 美式男聲 - 清澈自然美式捲舌)",
    "am_echo (🇺🇸 美式男聲 - 磁性中低音敘事)",
    "am_onyx (🇺🇸 美式男聲 - 醇厚低沉大叔音)",
    "am_fenrir (🇺🇸 美式男聲 - 深沉有故事感)",
    "am_adam (🇺🇸 美式男聲 - 經典沉穩)",
    "am_michael (🇺🇸 美式男聲 - 標準通用美式口音)",
    "am_santa (🇺🇸 美式男聲 - 溫暖慈祥長者低音)",
    "bm_fable (🇬🇧 英式男聲 - 寓言故事說書人腔／隱藏推薦)",
    "bm_george (🇬🇧 英式男聲 - 溫厚英國紳士)",
    "bm_daniel (🇬🇧 英式男聲 - 深夜電台磁性低音)",
    "bm_lewis (🇬🇧 英式男聲 - 柔和溫暖敘事)",
    "af_heart (🇺🇸 美式女聲 - 最自然溫柔王牌)",
    "af_nicole (🇺🇸 美式女聲 - ASMR 氣音耳語感)",
    "af_bella (🇺🇸 美式女聲 - 溫柔甜美)",
    "af_sky (🇺🇸 美式女聲 - 輕柔空靈氣息)",
    "af_nova (🇺🇸 美式女聲 - 現代知性)",
    "af_sarah (🇺🇸 美式女聲 - 清晰自然)",
    "af_aoede (🇺🇸 美式女聲 - 詩意文藝)",
    "af_kore (🇺🇸 美式女聲 - 柔和溫暖)",
    "af_alloy (🇺🇸 美式女聲 - 中性平穩)",
    "af_jessica (🇺🇸 美式女聲 - 親切自然)",
    "af_river (🇺🇸 美式女聲 - 沉靜舒緩)",
    "bf_emma (🇬🇧 英式女聲 - 優雅知性)",
    "bf_alice (🇬🇧 英式女聲 - 清晰古典)",
    "bf_isabella (🇬🇧 英式女聲 - 溫婉柔美)",
    "bf_lily (🇬🇧 英式女聲 - 輕快自然)",
    "zf_xiaobei (🇨🇳 中文女聲 - 曉北)",
    "zf_xiaoni (🇨🇳 中文女聲 - 曉妮)",
    "zf_xiaoxiao (🇨🇳 中文女聲 - 曉曉)",
    "zf_xiaoyi (🇨🇳 中文女聲 - 曉伊)",
    "zm_yunxi (🇨🇳 中文男聲 - 雲希)",
    "zm_yunjian (🇨🇳 中文男聲 - 雲健)",
    "zm_yunyang (🇨🇳 中文男聲 - 雲揚)",
    "zm_yunxia (🇨🇳 中文男聲 - 雲夏)",
    "jf_alpha (🇯🇵 日文女聲 - Alpha)",
    "jf_gongitsune (🇯🇵 日文女聲 - 說書溫柔腔)",
    "jm_kumo (🇯🇵 日文男聲 - Kumo)",
    "ff_siwis (🇫🇷 法文女聲 - Siwis)",
    "if_sara (🇮🇹 義大利文女聲 - Sara)",
    "im_nicola (🇮🇹 義大利文男聲 - Nicola)",
    "ef_dora (🇪🇸 西班牙文女聲 - Dora)",
    "em_alex (🇪🇸 西班牙文男聲 - Alex)"
]

bg_options = [
    "🌧️ 窗外細雨聲",
    "🔥 溫暖壁爐柴火聲",
    "📻 復古黑膠唱片底噪",
    "🎵 使用下方上傳的自訂音樂檔",
    "🔇 無背景音 (純人聲)"
]

demo = gr.Interface(
    fn=run_ui,
    inputs=[
        gr.Textbox(lines=6, label="1. 貼上或輸入你的文字", placeholder="同一行內的標點由 Kokoro 控制；按 Enter 隔行套用預設停頓；在任意位置寫 [pause:1.5] 可插入精準 1.5 秒停頓..."),
        gr.Dropdown(choices=voices, value=voices[0], label="2. 選擇聲音"),
        gr.Slider(minimum=0.5, maximum=2.0, value=0.9, step=0.1, label="3. 調整語速（預設 0.9）"),
        gr.Slider(minimum=0.0, maximum=3.0, value=0.8, step=0.1, label="4. 隔行（按 Enter 換行）之間的停頓秒數"),
        gr.Dropdown(choices=bg_options, value=bg_options[0], label="5. 選擇背景環境音 / 輕音樂"),
        gr.Audio(type="filepath", label="6. (選填) 上傳你自己的輕音樂 MP3 / WAV（選「使用自訂音樂檔」時生效）"),
        gr.Slider(minimum=0.01, maximum=0.40, value=0.08, step=0.01, label="7. 背景音音量大小（建議 0.05 ~ 0.12，襯托人聲不搶戲）")
    ],
    outputs=[
        gr.Audio(label="8. 完整混音成品（點播放試聽，或點右上角下載箭頭存成音檔）", autoplay=True),
        gr.Textbox(label="9. 執行狀態確認")
    ],
    title="🎙️Kokoro Text-to-Speech Gradio WebUI",
    description="本地運行｜完全離線免費｜可以商用"
)

demo.launch(inbrowser=True)


