from __future__ import annotations

import logging
import sys
from pathlib import Path

from modelscope import snapshot_download


MODEL_ID = "Systran/faster-whisper-large-v3"
MODEL_DIR = Path.home() / ".cache" / "voicebridge" / "models" / "large-v3"
LOG_PATH = Path(__file__).with_name("download_model.log")


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.FileHandler(LOG_PATH, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    try:
        snapshot_download(MODEL_ID, local_dir=str(MODEL_DIR), max_workers=2)
    except Exception:
        logging.exception("Medium model download failed")
        return 1
    if not (MODEL_DIR / "model.bin").is_file():
        logging.error("Download incomplete: model.bin is missing")
        return 2
    logging.info("Medium model download completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
