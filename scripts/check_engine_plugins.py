from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import settings  # noqa: E402
from app.tts.plugins import DevelopmentEnginePlugin, EnginePluginManager  # noqa: E402
from app.tts.registry import EngineRegistry  # noqa: E402


async def build_report() -> list[dict[str, object]]:
    registry = EngineRegistry()
    manager = EnginePluginManager(registry)
    manager.register(DevelopmentEnginePlugin(), source="builtin")
    manager.discover(
        module_specs=settings.engine_plugin_modules,
        load_entry_points=settings.engine_load_entry_points,
    )
    await manager.initialize_all(strict=False)
    try:
        return [
            {
                "provider": item.provider.value,
                "plugin_name": item.plugin_name,
                "plugin_version": item.plugin_version,
                "api_version": item.api_version,
                "source": item.source,
                "state": item.state.value,
                "healthy": item.healthy,
                "initialized": item.initialized,
                "required": item.required,
                "message": item.message,
            }
            for item in manager.snapshots()
        ]
    finally:
        await manager.shutdown_all()


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect AI Voice Studio engine plugins")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()
    report = asyncio.run(build_report())
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("=== AI Voice Studio Engine Plugins ===")
        for item in report:
            print(
                f"{item['provider']}: {item['state']} "
                f"({item['plugin_name']} {item['plugin_version']}, {item['source']})"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
