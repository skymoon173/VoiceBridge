# VoiceBridge

VoiceBridge is a Windows local voice-to-text input tool powered by Whisper.

Hold either the left or right `Alt` key to record. Release `Alt` to transcribe,
return to the original application, and paste the recognized text at the
original cursor position.

## Features

- Hold `Alt` to record and release it to transcribe.
- Automatically pastes text into Codex, browsers, chat applications, and other
  text fields.
- Supports Chinese, English, and mixed-language speech.
- Converts Chinese transcription output to Simplified Chinese.
- Runs speech recognition locally.
- Uses an NVIDIA GPU when available and falls back to CPU.
- Includes a microphone level diagnostic tool.

## Install From Source

Run:

```powershell
setup.bat
```

Download the speech model:

```powershell
scripts\download_model.bat
```

Start VoiceBridge:

```powershell
run.bat
```

## Usage

1. Click the text field where the transcription should be inserted.
2. Hold `Alt` and speak.
3. Release `Alt`.
4. Wait for the recognized text to be pasted at the original cursor position.

The `Space` key is a normal typing key and is **not** used to start recording.

## Model Storage

Downloaded models are stored outside the project:

```text
C:\Users\<username>\.cache\voicebridge\models\<model-name>\
```

Models are not committed to Git or bundled in the Windows ZIP.

## Project Layout

- `src/`: application and model-downloader source code.
- `scripts/`: startup, model download, and Windows build scripts.
- `tools/`: reusable microphone diagnostics.
- `docs/`: project documentation.
- `release/`: generated packages, ignored by Git.

See [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) for details.

## Privacy

Speech recognition runs locally. Network access is needed only when downloading
models or dependencies.

## License

VoiceBridge uses the MIT License. See
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for dependency licenses.
