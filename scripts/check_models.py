from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import settings  # noqa: E402
from app.model_manager import ModelManager  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Kiểm tra Model Manager")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()

    manager = ModelManager(Path(settings.model_root))
    catalog = manager.catalog.list()
    installations = manager.list_installations()
    payload = {
        "model_root": str(Path(settings.model_root).resolve()),
        "catalog_count": len(catalog),
        "installation_count": len(installations),
        "catalog": [f"{item.model_id}@{item.version}" for item in catalog],
        "installations": [
            {
                "model_id": item.model_id,
                "version": item.version,
                "state": item.state.value,
                "active": item.active,
                "installed_bytes": item.installed_bytes,
            }
            for item in installations
        ],
        "storage": manager.storage_usage(),
    }
    if args.as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("=== AI Voice Studio Model Manager ===")
        print(f"Model root: {payload['model_root']}")
        print(f"Catalog manifests: {payload['catalog_count']}")
        print(f"Installed versions: {payload['installation_count']}")
        for item in payload["installations"]:
            marker = "active" if item["active"] else "inactive"
            print(
                f"- {item['model_id']}@{item['version']}: "
                f"{item['state']} ({marker}, {item['installed_bytes']} bytes)"
            )
        print(f"Storage total: {payload['storage']['total_bytes']} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
