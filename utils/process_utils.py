"""Cross-platform helpers for identifying the game process."""

from __future__ import annotations

import psutil


def game_process_matches(proc: psutil.Process, configured_name: str, info: dict | None = None) -> bool:
    """Return True if *proc* is the game itself, not a Steam/Proton launcher.

    Wine truncates process names to 15 characters (``LimbusCompany.e``), so the
    name check uses the stem without ``.exe``.  The command line is only
    inspected at position 0: launch helpers have the game path as an argument,
    which must not make them look like the game.
    """
    configured = (configured_name or "LimbusCompany.exe").lower()
    stem = configured.removesuffix(".exe")
    info = info or {}
    try:
        name = info.get("name")
        if name is None:
            name = proc.name()
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
        return False
    name = (name or "").lower()
    if stem and stem in name:
        return True
    try:
        cmdline = info.get("cmdline")
        if cmdline is None:
            cmdline = proc.cmdline()
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
        return False
    if not cmdline:
        return False
    first = str(cmdline[0]).lower()
    return bool(stem and stem in first)


def iter_game_processes(configured_name: str):
    """Yield the actual game process(es)."""
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            if game_process_matches(proc, configured_name, proc.info):
                yield proc
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
