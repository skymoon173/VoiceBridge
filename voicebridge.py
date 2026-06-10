from __future__ import annotations

import ctypes
import json
import os
import queue
import tempfile
import threading
import tkinter as tk
import wave
from pathlib import Path
from tkinter import messagebox, ttk

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel
from pynput import keyboard
from opencc import OpenCC


APP_NAME = "VoiceBridge"
SAMPLE_RATE = 16_000
CHANNELS = 1
HOTKEYS = {keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r, keyboard.Key.alt_gr}
CONFIG_PATH = Path.home() / ".voicebridge.json"
LOCAL_MODELS_PATH = Path.home() / ".cache" / "voicebridge" / "models"
USER32 = ctypes.windll.user32
SIMPLIFIER = OpenCC("t2s")


class VoiceBridge:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.geometry("660x470")
        self.root.minsize(580, 400)

        self.recording = False
        self.hotkey_pressed = False
        self.target_window = 0
        self.frames: list[np.ndarray] = []
        self.stream: sd.InputStream | None = None
        self.model: WhisperModel | None = None
        self.model_key = ""
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()

        config = self.load_config()
        self.model_size = tk.StringVar(value=config.get("model", "medium"))
        self.language = tk.StringVar(value=config.get("language", "zh"))
        self.device = tk.StringVar(value=config.get("device", "auto"))
        self.auto_paste = tk.BooleanVar(value=config.get("auto_paste", True))
        self.auto_send = tk.BooleanVar(value=config.get("auto_send", False))
        self.status = tk.StringVar(value="准备就绪：在 Codex 输入框按住 Alt 说话")

        self.build_ui()
        self.listener = keyboard.Listener(
            on_press=self.on_key_press,
            on_release=self.on_key_release,
        )
        self.listener.start()
        self.root.after(80, self.process_events)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def build_ui(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("vista")
        style.configure("Title.TLabel", font=("Microsoft YaHei UI", 20, "bold"))
        style.configure("Status.TLabel", font=("Microsoft YaHei UI", 11))

        shell = ttk.Frame(self.root, padding=22)
        shell.pack(fill="both", expand=True)
        ttk.Label(shell, text="VoiceBridge", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            shell,
            text="在 Codex 输入框按住 Alt 录音，松开后自动转写到原光标处",
        ).pack(anchor="w", pady=(4, 18))

        settings = ttk.LabelFrame(shell, text="识别设置", padding=12)
        settings.pack(fill="x")
        ttk.Label(settings, text="模型").grid(row=0, column=0, sticky="w")
        ttk.Combobox(
            settings,
            textvariable=self.model_size,
            values=("small", "medium", "large-v3"),
            state="readonly",
            width=12,
        ).grid(row=0, column=1, padx=(8, 22), sticky="w")
        ttk.Label(settings, text="语言").grid(row=0, column=2, sticky="w")
        ttk.Combobox(
            settings,
            textvariable=self.language,
            values=("zh", "en", "auto"),
            state="readonly",
            width=10,
        ).grid(row=0, column=3, padx=(8, 22), sticky="w")
        ttk.Label(settings, text="运算设备").grid(row=0, column=4, sticky="w")
        ttk.Combobox(
            settings,
            textvariable=self.device,
            values=("auto", "cuda", "cpu"),
            state="readonly",
            width=10,
        ).grid(row=0, column=5, padx=(8, 0), sticky="w")
        ttk.Checkbutton(
            settings, text="转写后自动粘贴到原窗口", variable=self.auto_paste
        ).grid(row=1, column=0, columnspan=3, pady=(12, 0), sticky="w")
        ttk.Checkbutton(
            settings, text="粘贴后自动按回车发送", variable=self.auto_send
        ).grid(row=1, column=3, columnspan=3, pady=(12, 0), sticky="w")

        status_box = ttk.Frame(shell, padding=(0, 18))
        status_box.pack(fill="x")
        self.indicator = tk.Canvas(
            status_box, width=18, height=18, highlightthickness=0
        )
        self.indicator.pack(side="left", padx=(0, 9))
        self.indicator_dot = self.indicator.create_oval(2, 2, 16, 16, fill="#22c55e")
        ttk.Label(status_box, textvariable=self.status, style="Status.TLabel").pack(
            side="left"
        )

        ttk.Label(shell, text="最近一次转写").pack(anchor="w")
        self.output = tk.Text(
            shell,
            height=9,
            wrap="word",
            font=("Microsoft YaHei UI", 11),
            padx=10,
            pady=10,
        )
        self.output.pack(fill="both", expand=True, pady=(6, 12))

        actions = ttk.Frame(shell)
        actions.pack(fill="x")
        ttk.Button(actions, text="复制转写", command=self.copy_output).pack(side="left")
        ttk.Button(actions, text="测试麦克风", command=self.test_microphone).pack(
            side="left", padx=8
        )
        ttk.Button(actions, text="保存设置", command=self.save_config).pack(side="right")

    def load_config(self) -> dict:
        try:
            return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}

    def save_config(self, notify: bool = True) -> None:
        config = {
            "model": self.model_size.get(),
            "language": self.language.get(),
            "device": self.device.get(),
            "auto_paste": self.auto_paste.get(),
            "auto_send": self.auto_send.get(),
        }
        CONFIG_PATH.write_text(
            json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        if notify:
            self.set_status("设置已保存", "#22c55e")

    def on_key_press(self, key: keyboard.Key | keyboard.KeyCode | None) -> None:
        if key not in HOTKEYS:
            return
        try:
            self.listener.suppress_event()
        except Exception:
            pass
        if self.hotkey_pressed:
            return
        self.hotkey_pressed = True
        self.target_window = USER32.GetForegroundWindow()
        self.events.put(("start", None))

    def on_key_release(self, key: keyboard.Key | keyboard.KeyCode | None) -> None:
        if key not in HOTKEYS:
            return
        try:
            self.listener.suppress_event()
        except Exception:
            pass
        if not self.hotkey_pressed:
            return
        self.hotkey_pressed = False
        self.events.put(("stop", None))

    def process_events(self) -> None:
        try:
            while True:
                event, payload = self.events.get_nowait()
                if event == "start":
                    self.start_recording()
                elif event == "stop":
                    self.stop_recording()
                elif event == "status":
                    text, color = payload
                    self.set_status(str(text), str(color))
                elif event == "result":
                    self.show_result(str(payload))
                elif event == "error":
                    self.set_status("发生错误", "#ef4444")
                    messagebox.showerror(APP_NAME, str(payload))
        except queue.Empty:
            pass
        self.root.after(80, self.process_events)

    def audio_callback(
        self,
        indata: np.ndarray,
        frames: int,
        time_info: object,
        status: sd.CallbackFlags,
    ) -> None:
        if status:
            self.events.put(("status", (f"录音警告：{status}", "#f59e0b")))
        if self.recording:
            self.frames.append(indata.copy())

    def start_recording(self) -> None:
        if self.recording:
            return
        try:
            self.frames = []
            self.recording = True
            self.stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=CHANNELS,
                dtype="float32",
                callback=self.audio_callback,
            )
            self.stream.start()
            self.set_status("正在录音，松开 Alt 开始转写", "#ef4444")
        except Exception as exc:
            self.recording = False
            self.events.put(("error", f"无法启动麦克风：{exc}"))

    def stop_recording(self) -> None:
        if not self.recording:
            return
        self.recording = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        if not self.frames:
            self.set_status("没有录到声音", "#f59e0b")
            return
        audio = np.concatenate(self.frames, axis=0)
        settings = {
            "model": self.model_size.get(),
            "language": self.language.get(),
            "device": self.device.get(),
        }
        self.set_status("正在转写，请稍候", "#3b82f6")
        threading.Thread(
            target=self.transcribe, args=(audio, settings), daemon=True
        ).start()

    def get_model(self, settings: dict[str, str]) -> WhisperModel:
        selected_device = settings["device"]
        if selected_device == "auto":
            selected_device = "cuda"
        compute_type = "int8_float16" if selected_device == "cuda" else "int8"
        local_model = LOCAL_MODELS_PATH / settings["model"]
        model_source = (
            str(local_model) if (local_model / "model.bin").exists() else settings["model"]
        )
        key = f"{model_source}:{selected_device}:{compute_type}"
        if self.model is None or self.model_key != key:
            try:
                self.model = WhisperModel(
                    model_source,
                    device=selected_device,
                    compute_type=compute_type,
                )
            except Exception:
                if settings["device"] != "auto":
                    raise
                self.events.put(("status", ("GPU 不可用，正在切换到 CPU", "#f59e0b")))
                selected_device = "cpu"
                compute_type = "int8"
                key = f"{model_source}:{selected_device}:{compute_type}"
                self.model = WhisperModel(
                    model_source,
                    device=selected_device,
                    compute_type=compute_type,
                )
            self.model_key = key
        return self.model

    def transcribe(self, audio: np.ndarray, settings: dict[str, str]) -> None:
        temp_path = ""
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp:
                temp_path = temp.name
            signal = audio[:, 0].astype(np.float32)
            raw_rms = float(np.sqrt(np.mean(signal * signal)))
            raw_peak = float(np.max(np.abs(signal)))
            pcm = (np.clip(signal, -1.0, 1.0) * 32767).astype(np.int16)
            self.events.put((
                "status",
                (
                    f"原始录音：峰值 {raw_peak:.4f}，RMS {raw_rms:.4f}；正在转写",
                    "#3b82f6",
                ),
            ))
            level = "过小" if raw_peak < 0.005 else ("过大/可能失真" if raw_peak > 0.95 else "正常")
            self.events.put((
                "status",
                (
                    f"录音音量：{level}；峰值 {raw_peak:.4f}，RMS {raw_rms:.4f}；正在转写",
                    "#3b82f6",
                ),
            ))
            self.events.put((
                "status",
                (
                    f"录音音量：峰值 {raw_peak:.6f}，均方根 {raw_rms:.6f}；正在转写",
                    "#3b82f6",
                ),
            ))
            with wave.open(temp_path, "wb") as wav:
                wav.setnchannels(CHANNELS)
                wav.setsampwidth(2)
                wav.setframerate(SAMPLE_RATE)
                wav.writeframes(pcm.tobytes())

            language = None if settings["language"] == "auto" else settings["language"]
            segments, _ = self.get_model(settings).transcribe(
                temp_path,
                language=language,
                vad_filter=True,
                beam_size=5,
                                temperature=0.0,
                condition_on_previous_text=False,            )
            text = "".join(segment.text for segment in segments).strip()
            if text:
                self.events.put(("result", text))
            else:
                self.events.put(("status", ("没有识别到有效语音", "#f59e0b")))
        except Exception as exc:
            self.events.put(("error", f"语音转写失败：{exc}"))
        finally:
            if temp_path:
                try:
                    os.unlink(temp_path)
                except OSError:
                    pass

    def show_result(self, text: str) -> None:
        text = SIMPLIFIER.convert(text)
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.set_status("转写完成", "#22c55e")
        if self.auto_paste.get():
            self.paste_text(text)

    def paste_text(self, text: str) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()
        if self.target_window:
            USER32.ShowWindow(self.target_window, 9)
            USER32.SetForegroundWindow(self.target_window)
        controller = keyboard.Controller()

        def paste() -> None:
            controller.press(keyboard.Key.ctrl)
            controller.press("v")
            controller.release("v")
            controller.release(keyboard.Key.ctrl)
            if self.auto_send.get():
                self.root.after(180, lambda: controller.press(keyboard.Key.enter))
                self.root.after(220, lambda: controller.release(keyboard.Key.enter))

        self.root.after(220, paste)

    def copy_output(self) -> None:
        text = self.output.get("1.0", "end").strip()
        if text:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.set_status("转写已复制", "#22c55e")

    def test_microphone(self) -> None:
        try:
            device = sd.query_devices(kind="input")
            self.set_status(f"麦克风可用：{device['name']}", "#22c55e")
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"未找到可用麦克风：{exc}")

    def set_status(self, text: str, color: str) -> None:
        self.status.set(text)
        self.indicator.itemconfigure(self.indicator_dot, fill=color)

    def close(self) -> None:
        self.save_config(notify=False)
        self.listener.stop()
        if self.stream:
            self.stream.stop()
            self.stream.close()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    VoiceBridge().run()
