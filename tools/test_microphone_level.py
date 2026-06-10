from __future__ import annotations

from pathlib import Path

import numpy as np
import sounddevice as sd


OLD_PEAK = 3.0517578125e-05
LOG_PATH = Path(__file__).with_suffix(".log")


def dbfs(value: float) -> float:
    return float(20 * np.log10(max(value, 1e-12)))


device = sd.query_devices(kind="input")
print("当前默认麦克风：", device["name"])
print("请正常说话 5 秒……")
audio = sd.rec(5 * 16_000, samplerate=16_000, channels=1, dtype="float32")
sd.wait()

x = audio[:, 0].astype(np.float64)
absolute = np.abs(x)
peak = float(np.max(absolute))
rms = float(np.sqrt(np.mean(x * x)))
p95 = float(np.percentile(absolute, 95))
noise = float(np.percentile(absolute, 20))
clip = float(np.mean(absolute >= 0.98) * 100)
improvement = peak / OLD_PEAK if OLD_PEAK else 0

if peak < 0.005 or rms < 0.001:
    verdict = "音量仍然偏小，识别可能漏字。"
elif peak > 0.95 or clip > 0.01:
    verdict = "音量过大并存在削波，建议降低麦克风增益。"
elif -30 <= dbfs(rms) <= -12 and -12 <= dbfs(peak) <= -3:
    verdict = "音量非常理想，适合语音识别。"
else:
    verdict = "音量可以使用，仍有少量优化空间。"

result = f"""当前默认麦克风：{device["name"]}
峰值：{peak:.6f} ({dbfs(peak):.1f} dBFS)
RMS：{rms:.6f} ({dbfs(rms):.1f} dBFS)
95% 电平：{p95:.6f}
背景电平参考：{noise:.6f}
削波比例：{clip:.6f}%
相比旧麦克风测试峰值：约 {improvement:.1f} 倍
结论：{verdict}
"""
print()
print(result)
LOG_PATH.write_text(result, encoding="utf-8")
print(f"测试日志已保存：{LOG_PATH}")
