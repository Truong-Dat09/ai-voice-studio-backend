from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import shutil
from typing import Any

from app.core.config import settings
from app.tts.kokoro import KokoroDevice, KokoroRuntimeConfig, NativeKokoroBackend


def build_report() -> dict[str, Any]:
    config = KokoroRuntimeConfig(
        lang_code=settings.kokoro_lang_code,
        device=KokoroDevice(settings.kokoro_device),
        default_voice=settings.kokoro_default_voice,
    )
    backend = NativeKokoroBackend(config)
    status = backend.status()
    package_version: str | None = None
    if importlib.util.find_spec("kokoro") is not None:
        package_version = importlib.metadata.version("kokoro")
    return {
        "enabled": settings.kokoro_enabled,
        "package_installed": status.available,
        "package_version": package_version,
        "espeak_ng_in_path": shutil.which("espeak-ng") is not None,
        "device": settings.kokoro_device,
        "lang_code": settings.kokoro_lang_code,
        "default_voice": settings.kokoro_default_voice,
        "sample_rate": status.sample_rate,
        "supported_languages": ["en"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect Kokoro runtime readiness")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = build_report()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("=== AI Voice Studio Kokoro Runtime ===")
        for key, value in report.items():
            print(f"{key}: {value}")
    return 0 if report["package_installed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
