#!/usr/bin/env python3
"""Expose this checkout as a Codex Desktop skill without copying generated media."""
import os
from pathlib import Path
import shutil
import sys


def main():
    source = Path(__file__).resolve().parents[1]
    destination = Path.home() / ".agents" / "skills" / "reelforge"
    legacy = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "skills" / "reelforge"
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_symlink() and destination.resolve() == source:
        print(f"Already installed: {destination}")
    elif destination.exists() or destination.is_symlink():
        sys.exit(f"Existing skill at {destination}; inspect it before replacing")
    elif os.name == "nt":
        shutil.copytree(source, destination, ignore=shutil.ignore_patterns(
            ".git", ".venv", "work", "shorts", "__pycache__", "*.mp4", "*.mov", "*.pyc"))
        print(f"Installed copy: {destination}")
    else:
        destination.symlink_to(source, target_is_directory=True)
        print(f"Installed: {destination} -> {source}")
    if legacy.is_symlink() and legacy.resolve() == source:
        legacy.unlink()
        print(f"Removed old install path: {legacy}")


if __name__ == "__main__":
    main()
