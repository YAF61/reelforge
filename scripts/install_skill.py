#!/usr/bin/env python3
"""Expose this checkout as an Agent Skill for Codex, Claude Code and Antigravity."""
import argparse
import os
from pathlib import Path
import shutil
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", choices=("all", "codex", "claude", "antigravity"),
                        default="all", help="agent to install for (default: all)")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    home = Path.home()
    destinations = {
        "codex": home / ".agents" / "skills" / "reelforge",
        "claude": home / ".claude" / "skills" / "reelforge",
        "antigravity": home / ".gemini" / "config" / "skills" / "reelforge",
    }
    selected = destinations if args.agent == "all" else {args.agent: destinations[args.agent]}
    conflicts = [str(path) for path in selected.values()
                 if (path.exists() or path.is_symlink()) and
                 not (path.is_symlink() and path.resolve() == source)]
    if conflicts:
        sys.exit("Existing skill at " + ", ".join(conflicts) + "; inspect before replacing")
    for agent, destination in selected.items():
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.is_symlink():
            print(f"Already installed for {agent}: {destination}")
        elif os.name == "nt":
            shutil.copytree(source, destination, ignore=shutil.ignore_patterns(
                ".git", ".venv", "work", "shorts", "__pycache__", "*.mp4", "*.mov", "*.pyc"))
            print(f"Installed copy for {agent}: {destination}")
        else:
            destination.symlink_to(source, target_is_directory=True)
            print(f"Installed for {agent}: {destination} -> {source}")
    if "codex" in selected:
        legacy = Path(os.environ.get("CODEX_HOME", home / ".codex")) / "skills" / "reelforge"
        if legacy.is_symlink() and legacy.resolve() == source:
            legacy.unlink()
            print(f"Removed old install path: {legacy}")


if __name__ == "__main__":
    main()
