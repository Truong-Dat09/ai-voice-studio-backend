from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.cli.engine_platform import (  # noqa: E402
    build_platform_report,
    write_human_report,
    write_json_report,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Kiểm tra nền tảng engine AI Voice Studio")
    parser.add_argument("--json", action="store_true", help="Xuất kết quả dạng JSON")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        report = build_platform_report()
        if args.json:
            write_json_report(report, sys.stdout)
        else:
            write_human_report(report, sys.stdout)
    except Exception as exc:
        print(f"Không thể kiểm tra engine platform: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
