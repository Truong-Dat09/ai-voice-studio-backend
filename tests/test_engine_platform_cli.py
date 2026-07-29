from __future__ import annotations

import io
import json

from app.cli.engine_platform import write_human_report, write_json_report


def _report() -> dict[str, object]:
    return {
        "hardware": {
            "operating_system": "Windows",
            "architecture": "AMD64",
            "cpu_name": "Test CPU",
            "logical_cpu_count": 8,
            "memory_gb": 16.0,
            "nvidia_gpu_name": None,
            "nvidia_vram_gb": None,
        },
        "providers": [
            {
                "provider": "piper",
                "display_name": "Piper",
                "state": "missing",
                "reason": "Chưa cài runtime/model của engine.",
                "detected_version": None,
            }
        ],
        "recommendation": {
            "provider": "development",
            "device": "cpu",
            "tier": "standard",
            "reason": "Dùng engine kiểm thử.",
        },
    }


def test_write_human_report() -> None:
    output = io.StringIO()
    write_human_report(_report(), output)
    rendered = output.getvalue()
    assert "AI Voice Studio Engine Platform" in rendered
    assert "Piper: missing" in rendered
    assert "Khuyến nghị: development trên cpu" in rendered


def test_write_json_report() -> None:
    output = io.StringIO()
    write_json_report(_report(), output)
    payload = json.loads(output.getvalue())
    assert payload["hardware"]["operating_system"] == "Windows"
    assert payload["recommendation"]["provider"] == "development"
