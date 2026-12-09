"""The version of the CLI a backend runs on, for the cycle_run card.

Post-freeze the arms run on newer models and the CLIs update themselves, so a
card that names only `backend:model` cannot tell two CLI builds apart. This
reads `<cli> --version` once per process and keeps the first dotted number
(`2.1.332 (Claude Code)` -> `2.1.332`, `codex-cli 0.172.0` -> `0.172.0`,
`grok 1.0.92 (b06…)` -> `1.0.92`).

Fail-soft: a missing binary, a timeout or output without a version is `None`
on the card, never a failed cycle. `api` runs no CLI, so it is always `None`.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable
from functools import cache
from typing import Final

# `deepseek` is the claude CLI pointed at another endpoint (`backends/claude.py`).
CLI_BINARY: Final[dict[str, str]] = {
    "claude": "claude",
    "deepseek": "claude",
    "codex": "codex",
    "cursor": "cursor-agent",
    "grok": "grok",
}

_VERSION: Final = re.compile(r"\d+(?:\.\d+)+")
_TIMEOUT_S: Final = 10

type RunVersion = Callable[[list[str]], str]


def _run(argv: list[str]) -> str:
    completed = subprocess.run(
        argv, capture_output=True, text=True, timeout=_TIMEOUT_S, check=False
    )
    return (completed.stdout or "") + (completed.stderr or "")


def read_cli_version(backend: str, run: RunVersion = _run) -> str | None:
    """`backend`'s CLI version, or `None` when there is no CLI or it cannot be read."""
    binary = CLI_BINARY.get(backend)
    if binary is None:
        return None
    try:
        output = run([binary, "--version"])
    except (OSError, subprocess.SubprocessError):
        return None
    match = _VERSION.search(output)
    return match.group(0) if match else None


@cache
def cli_version(backend: str) -> str | None:
    """`read_cli_version` with the real subprocess, read once per process."""
    return read_cli_version(backend)
