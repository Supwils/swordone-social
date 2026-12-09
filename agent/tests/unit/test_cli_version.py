"""`llm/cli_version.py`: the CLI version a cycle_run card carries."""

from __future__ import annotations

import subprocess

import pytest

from swil_agent.llm import cli_version as cv


def _fixed(output: str) -> cv.RunVersion:
    def run(argv: list[str]) -> str:
        assert argv[1] == "--version"
        return output

    return run


@pytest.mark.parametrize(
    ("backend", "output", "expected"),
    [
        ("claude", "2.1.332 (Claude Code)\n", "2.1.332"),
        ("deepseek", "2.1.332 (Claude Code)\n", "2.1.332"),
        ("codex", "codex-cli 0.172.0\n", "0.172.0"),
        ("grok", "grok 1.0.92 (b06756fd6256)\n", "1.0.92"),
        ("cursor", "2026.10.22-abc123\n", "2026.10.22"),
    ],
)
def test_the_first_dotted_number_is_the_version(backend: str, output: str, expected: str) -> None:
    assert cv.read_cli_version(backend, _fixed(output)) == expected


def test_each_backend_asks_its_own_binary() -> None:
    seen: list[str] = []

    def run(argv: list[str]) -> str:
        seen.append(argv[0])
        return "1.0"

    for backend in ("claude", "deepseek", "codex", "cursor", "grok"):
        cv.read_cli_version(backend, run)
    assert seen == ["claude", "claude", "codex", "cursor-agent", "grok"]


def test_a_backend_without_a_cli_reads_nothing() -> None:
    def run(argv: list[str]) -> str:
        raise AssertionError("api runs no CLI")

    assert cv.read_cli_version("api", run) is None


def test_output_without_a_version_is_none() -> None:
    assert cv.read_cli_version("claude", _fixed("command not found")) is None


@pytest.mark.parametrize(
    "error",
    [FileNotFoundError("claude"), subprocess.TimeoutExpired(["claude"], 10)],
)
def test_a_missing_or_hung_binary_is_none_not_an_error(error: Exception) -> None:
    def run(argv: list[str]) -> str:
        raise error

    assert cv.read_cli_version("claude", run) is None


def test_the_default_runner_reads_stdout_and_stderr(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def fake_run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(argv)
        assert kwargs["timeout"] == 10
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="grok 1.0.92\n")

    monkeypatch.setattr(cv.subprocess, "run", fake_run)
    cv.cli_version.cache_clear()
    try:
        assert cv.cli_version("grok") == "1.0.92"
        assert cv.cli_version("grok") == "1.0.92"
    finally:
        cv.cli_version.cache_clear()
    assert calls == [["grok", "--version"]]
