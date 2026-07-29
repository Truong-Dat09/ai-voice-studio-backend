from __future__ import annotations

import argparse
from pathlib import Path

from app.services.backup_service import BackupService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Back up AI Voice Studio storage.")
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    manifest = BackupService().create_storage_backup(args.source, args.destination)
    print(manifest.archive)
    print(manifest.sha256)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
