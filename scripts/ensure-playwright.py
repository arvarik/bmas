#!/usr/bin/env python3
"""Install Playwright Chromium and Linux OS dependencies only when missing.

This helper keeps browser setup self-healing across CI caches and local
developer machines:

1. Check the Playwright browser cache directory against the exact
   revisions declared in ``mission-control/node_modules/playwright-core/browsers.json``.
   Run ``playwright install chromium`` only when the expected cached
   browser directories or binaries are absent.
2. On Linux, inspect the cached Chromium executables with ``ldd`` and run
   ``playwright install-deps chromium`` only if any shared library reports
   ``not found`` (or no executable binary is discovered).
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

BROWSER_DIR_PREFIXES = {
    "chromium": "chromium-",
    "chromium-headless-shell": "chromium_headless_shell-",
    "ffmpeg": "ffmpeg-",
}
LINUX_BINARY_NAMES = ("chrome", "chrome-headless-shell", "headless_shell")


def playwright_cache_dir(
    mission_control_dir: Path,
    *,
    env: dict[str, str] | None = None,
    system: str | None = None,
) -> Path:
    """Resolve the Playwright browser cache directory."""
    env_map = os.environ if env is None else env
    configured = env_map.get("PLAYWRIGHT_BROWSERS_PATH", "").strip()
    if configured == "0":
        return mission_control_dir / "node_modules" / "playwright-core" / ".local-browsers"
    if configured:
        return Path(configured)
    host_system = platform.system() if system is None else system
    if host_system == "Darwin":
        return Path.home() / "Library" / "Caches" / "ms-playwright"
    return Path.home() / ".cache" / "ms-playwright"


def expected_revisions(mission_control_dir: Path) -> dict[str, str]:
    """Read pinned Chromium and FFmpeg revisions from playwright-core."""
    browsers_json = (
        mission_control_dir / "node_modules" / "playwright-core" / "browsers.json"
    )
    if not browsers_json.is_file():
        return {}
    document = json.loads(browsers_json.read_text(encoding="utf-8"))
    revisions: dict[str, str] = {}
    for entry in document.get("browsers", []):
        name = entry.get("name")
        revision = entry.get("revision")
        if name in BROWSER_DIR_PREFIXES and isinstance(revision, str) and revision:
            revisions[name] = revision
    return revisions


def browser_dir_for(cache_dir: Path, browser_name: str, revision: str) -> Path:
    return cache_dir / f"{BROWSER_DIR_PREFIXES[browser_name]}{revision}"


def _is_executable_file(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def find_chromium_binaries(
    cache_dir: Path,
    revisions: dict[str, str] | None = None,
    *,
    system: str | None = None,
) -> list[Path]:
    """Locate cached Chromium binaries inside the Playwright cache."""
    if not cache_dir.is_dir():
        return []
    host_system = platform.system() if system is None else system
    roots: list[Path] = []
    if revisions:
        for browser_name in ("chromium", "chromium-headless-shell"):
            rev = revisions.get(browser_name)
            if rev:
                candidate = browser_dir_for(cache_dir, browser_name, rev)
                if candidate.is_dir():
                    roots.append(candidate)
    else:
        for prefix in ("chromium-", "chromium_headless_shell-"):
            roots.extend(
                sorted(p for p in cache_dir.iterdir() if p.is_dir() and p.name.startswith(prefix))
            )

    found: list[Path] = []
    for root in roots:
        if host_system == "Linux":
            for path in sorted(root.rglob("*")):
                if path.name in LINUX_BINARY_NAMES and _is_executable_file(path):
                    found.append(path)
        else:
            for path in sorted(root.rglob("*")):
                if _is_executable_file(path) and (
                    path.name in LINUX_BINARY_NAMES
                    or path.name in ("Google Chrome for Testing", "Chromium")
                ):
                    found.append(path)
    return found


def has_cached_chromium(
    cache_dir: Path,
    revisions: dict[str, str],
    *,
    system: str | None = None,
) -> bool:
    """Return True when every expected Chromium browser directory is intact."""
    if not revisions.get("chromium"):
        return False
    for browser_name, revision in revisions.items():
        directory = browser_dir_for(cache_dir, browser_name, revision)
        if not directory.is_dir():
            return False
        if not (directory / "INSTALLATION_COMPLETE").is_file():
            return False
    return bool(find_chromium_binaries(cache_dir, revisions, system=system))


def missing_shared_libraries(
    binaries: list[Path],
    *,
    run_fn: Any = subprocess.run,
) -> list[str]:
    """Run ``ldd`` on Chromium binaries and return any missing library lines."""
    if not binaries:
        return ["no Chromium binary found to inspect with ldd"]
    if shutil.which("ldd") is None:
        return ["ldd command not found on PATH"]

    missing: list[str] = []
    for binary in binaries:
        completed = run_fn(
            ["ldd", str(binary)],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout or "").strip()
            missing.append(f"{binary}: ldd exited {completed.returncode}: {detail}")
            continue
        for line in completed.stdout.splitlines():
            if "not found" in line:
                missing.append(f"{binary}: {line.strip()}")
    return missing


def _playwright_cmd(mission_control_dir: Path) -> list[str]:
    local_bin = mission_control_dir / "node_modules" / ".bin" / "playwright"
    if local_bin.is_file():
        return [str(local_bin)]
    return ["npx", "--no-install", "playwright"]


def _run_playwright(mission_control_dir: Path, args: list[str], *, run_fn: Any = subprocess.run) -> None:
    cmd = [*_playwright_cmd(mission_control_dir), *args]
    completed = run_fn(cmd, cwd=mission_control_dir, check=False)
    if completed.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed with exit code {completed.returncode}")


def ensure_playwright(
    mission_control_dir: Path,
    *,
    env: dict[str, str] | None = None,
    system: str | None = None,
    run_fn: Any = subprocess.run,
) -> int:
    """Ensure Playwright Chromium and (on Linux) required shared libraries exist."""
    host_system = platform.system() if system is None else system
    cache_dir = playwright_cache_dir(mission_control_dir, env=env, system=host_system)
    revisions = expected_revisions(mission_control_dir)

    if has_cached_chromium(cache_dir, revisions, system=host_system):
        print(
            f"[playwright] Cache hit for chromium={revisions.get('chromium')} "
            f"in {cache_dir}; skipping browser download.",
            flush=True,
        )
    else:
        print(
            f"[playwright] Cache miss for chromium={revisions.get('chromium', 'unknown')} "
            f"in {cache_dir}; installing chromium...",
            flush=True,
        )
        _run_playwright(mission_control_dir, ["install", "chromium"], run_fn=run_fn)
        revisions = expected_revisions(mission_control_dir)

    if host_system != "Linux":
        print(
            f"[playwright] Non-Linux host ({host_system}); skipping install-deps.",
            flush=True,
        )
        return 0

    binaries = find_chromium_binaries(cache_dir, revisions or None, system=host_system)
    missing = missing_shared_libraries(binaries, run_fn=run_fn)
    if missing:
        print(
            "[playwright] Missing Chromium shared libraries detected via ldd; "
            "running install-deps chromium:",
            flush=True,
        )
        for entry in missing:
            print(f"  - {entry}", flush=True)
        _run_playwright(
            mission_control_dir, ["install-deps", "chromium"], run_fn=run_fn
        )
    else:
        print(
            f"[playwright] ldd verified shared libraries for {len(binaries)} "
            "Chromium binaries (0 missing); skipping install-deps.",
            flush=True,
        )
    return 0


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    mission_control_dir = repo_root / "mission-control"
    try:
        return ensure_playwright(mission_control_dir)
    except RuntimeError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
