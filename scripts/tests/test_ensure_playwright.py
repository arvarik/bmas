"""Tests for the self-healing Playwright installer script."""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "ensure_playwright", SCRIPTS_DIR / "ensure-playwright.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _setup_mc(tmp_path: Path, *, revision: str = "1255") -> tuple[Path, Path]:
    mc_dir = tmp_path / "mission-control"
    pw_core = mc_dir / "node_modules" / "playwright-core"
    pw_core.mkdir(parents=True)
    (pw_core / "browsers.json").write_text(
        json.dumps(
            {
                "browsers": [
                    {"name": "chromium", "revision": revision},
                    {"name": "chromium-headless-shell", "revision": revision},
                    {"name": "ffmpeg", "revision": "1013"},
                ]
            }
        ),
        encoding="utf-8",
    )
    bin_dir = mc_dir / "node_modules" / ".bin"
    bin_dir.mkdir(parents=True)
    pw_bin = bin_dir / "playwright"
    pw_bin.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    pw_bin.chmod(0o755)
    cache_dir = tmp_path / "ms-playwright"
    return mc_dir, cache_dir


def _populate_cache(cache_dir: Path, *, revision: str = "1255") -> None:
    chrome_dir = cache_dir / f"chromium-{revision}" / "chrome-linux64"
    chrome_dir.mkdir(parents=True)
    (cache_dir / f"chromium-{revision}" / "INSTALLATION_COMPLETE").touch()
    chrome = chrome_dir / "chrome"
    chrome.write_text("#!/bin/sh\n", encoding="utf-8")
    chrome.chmod(0o755)

    shell_dir = (
        cache_dir / f"chromium_headless_shell-{revision}" / "chrome-headless-shell-linux64"
    )
    shell_dir.mkdir(parents=True)
    (cache_dir / f"chromium_headless_shell-{revision}" / "INSTALLATION_COMPLETE").touch()
    shell = shell_dir / "chrome-headless-shell"
    shell.write_text("#!/bin/sh\n", encoding="utf-8")
    shell.chmod(0o755)

    ffmpeg_dir = cache_dir / "ffmpeg-1013"
    ffmpeg_dir.mkdir(parents=True)
    (ffmpeg_dir / "INSTALLATION_COMPLETE").touch()


def test_cache_hit_and_clean_ldd_skips_install_and_deps(tmp_path: Path, monkeypatch) -> None:
    module = _load_module()
    mc_dir, cache_dir = _setup_mc(tmp_path)
    _populate_cache(cache_dir)
    monkeypatch.setattr(module.shutil, "which", lambda name: "/usr/bin/ldd")

    invoked: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        invoked.append(list(cmd))
        if cmd[0] == "ldd":
            return subprocess.CompletedProcess(cmd, 0, stdout="\tlibc.so.6 => /lib/libc.so.6\n", stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    rc = module.ensure_playwright(
        mc_dir,
        env={"PLAYWRIGHT_BROWSERS_PATH": str(cache_dir)},
        system="Linux",
        run_fn=fake_run,
    )
    assert rc == 0
    assert len(invoked) == 2
    assert all(cmd[0] == "ldd" for cmd in invoked)


def test_cache_hit_with_missing_lib_runs_install_deps_only(tmp_path: Path, monkeypatch) -> None:
    module = _load_module()
    mc_dir, cache_dir = _setup_mc(tmp_path)
    _populate_cache(cache_dir)
    monkeypatch.setattr(module.shutil, "which", lambda name: "/usr/bin/ldd")

    invoked: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        invoked.append(list(cmd))
        if cmd[0] == "ldd":
            stdout = "\tlibnss3.so => not found\n" if "chrome-headless-shell" not in cmd[1] else "\tlibc.so.6 => /lib/libc.so.6\n"
            return subprocess.CompletedProcess(cmd, 0, stdout=stdout, stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    rc = module.ensure_playwright(
        mc_dir,
        env={"PLAYWRIGHT_BROWSERS_PATH": str(cache_dir)},
        system="Linux",
        run_fn=fake_run,
    )
    assert rc == 0
    pw_calls = [cmd[1:] for cmd in invoked if cmd[0] != "ldd"]
    assert pw_calls == [["install-deps", "chromium"]]


def test_cache_miss_installs_chromium_then_checks_ldd(tmp_path: Path, monkeypatch) -> None:
    module = _load_module()
    mc_dir, cache_dir = _setup_mc(tmp_path)
    monkeypatch.setattr(module.shutil, "which", lambda name: "/usr/bin/ldd")

    invoked: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        invoked.append(list(cmd))
        if cmd[0] != "ldd" and cmd[1:] == ["install", "chromium"]:
            _populate_cache(cache_dir)
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        if cmd[0] == "ldd":
            return subprocess.CompletedProcess(cmd, 0, stdout="\tlibc.so.6 => /lib/libc.so.6\n", stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    rc = module.ensure_playwright(
        mc_dir,
        env={"PLAYWRIGHT_BROWSERS_PATH": str(cache_dir)},
        system="Linux",
        run_fn=fake_run,
    )
    assert rc == 0
    pw_calls = [cmd[1:] for cmd in invoked if cmd[0] != "ldd"]
    assert pw_calls == [["install", "chromium"]]
    assert sum(1 for cmd in invoked if cmd[0] == "ldd") == 2
