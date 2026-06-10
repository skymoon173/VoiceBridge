# VoiceBridge

Windows 本地语音输入工具。按住 `Space` 录音，松开后通过本地 Whisper 模型转写，并自动粘贴到当前窗口。

## 功能

- 全局 `Space` 按住说话
- 本地语音识别，支持中文、英文和自动识别
- 自动使用 NVIDIA GPU，失败时回退到 CPU
- 中文转写通过剪贴板可靠输入
- 可选粘贴后自动按回车发送

## 安装与运行

推荐双击 `setup.bat` 安装，再双击 `run.bat` 启动。安装脚本会创建项目独立的 Python 3.12 环境。

```powershell
setup.bat
run.bat
```

首次转写会下载所选 Whisper 模型。默认 `medium` 模型适合兼顾速度和准确率。
国内网络建议先双击 `download_model.bat`，它会从 ModelScope 下载默认
`medium` 模型，并支持中断后重新运行继续下载。

## 使用

1. 启动 VoiceBridge。
2. 将光标放到 Codex、浏览器或聊天软件的输入框。
3. 按住 `Space` 说话，松开后等待转写。
4. 转写结果会自动粘贴到原来的输入框。

## 隐私

语音识别在本机运行。首次使用需要联网下载模型，之后可以离线转写。

## 当前限制

- 第一版仅支持 Windows。
- APK 或手机端尚未实现。
- 当前快捷键固定为 `Space`。
- 当前语音模型约 1.5 GB，模型尚未下载完成时无法进行首次转写。

## 许可证

VoiceBridge 使用 MIT License。第三方依赖说明见
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
