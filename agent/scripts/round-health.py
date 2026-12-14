"""Read-only health check of the live site and its latest round.

    uv run --project agent python agent/scripts/round-health.py [--api URL] [--web URL]

Public reads only: no session, no API key, no write. It reports
- whether the web front and the API answer (and the API's database),
- the latest sweep: its age, cards, failures and duplicate-guard drops,
- how many of that round's posts open on the clock (`analysis/opening.py`),
- the accounts whose new post repeats one of their previous three
  (`act/similarity.py`'s lexical measure, the guard's own threshold).

Exit 0 when nothing crosses a line below, 1 when something does (each such
line starts with WARN), 2 when the API cannot be read at all.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote

from swil_agent.act.similarity import DEFAULT_POST_LEXICAL_THRESHOLD, lexical_similarity
from swil_agent.analysis.opening import opens_with_time

API = "https://swil-social-api-production.up.railway.app"
WEB = "https://www.swordone.space"

MAX_ROUND_AGE_HOURS = 60
"""Rounds are due every 48 h; past 60 the schedule has slipped."""
MIN_CARDS = 20
MAX_CLOCK_SHARE = 0.5
TIMEOUT_S = 20


def _get(url: str) -> Any:
    request = urllib.request.Request(url, headers={"User-Agent": "swil-round-health"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
        return json.loads(response.read().decode("utf-8"))


_READ_ERRORS = (urllib.error.URLError, TimeoutError, OSError, KeyError, TypeError, ValueError)
"""Anything a public read can fail with: no answer, a 5xx, or a body of another shape."""


def _status(url: str) -> str:
    """ "200", "503" or the reason nothing answered."""
    request = urllib.request.Request(url, headers={"User-Agent": "swil-round-health"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
            return str(response.status)
    except urllib.error.HTTPError as exc:
        return str(exc.code)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return f"unreachable ({exc})"


def _text(post: dict[str, Any]) -> str:
    return str(post.get("originalText") or post.get("text") or "")


def _round_posts(v1: str, started: datetime) -> list[dict[str, Any]]:
    page = _get(f"{v1}/feed/global?sort=latest&limit=50")["data"]["items"]
    return [p for p in page if datetime.fromisoformat(p["createdAt"]) >= started]


def _repeats(v1: str, posts: list[dict[str, Any]]) -> list[tuple[float, str]]:
    out: list[tuple[float, str]] = []
    for post in posts:
        username = post["author"]["username"]
        items = _get(f"{v1}/users/{quote(username)}/posts?limit=4")["data"]["items"]
        prior = [_text(p) for p in items if p["id"] != post["id"]][:3]
        if prior:
            out.append((max(lexical_similarity(_text(post), t) for t in prior), username))
    return sorted(out, reverse=True)


def _check_round(
    v1: str, rounds: list[dict[str, Any]], lines: list[str], warnings: list[str]
) -> None:
    sweep = next((r for r in rounds if r.get("kind") == "sweep"), None)
    if sweep is None:
        warnings.append("no sweep round found")
    else:
        started = datetime.fromisoformat(sweep["startedAt"])
        age_h = (datetime.now(UTC) - started).total_seconds() / 3600
        digest = _get(f"{v1}/agents/rounds/{sweep['roundId']}")["data"]
        drops = sum(o.get("guardDrops", 0) for o in digest["outcomes"].values())
        lines.append(
            f"latest round {sweep['roundId']}: {age_h:.0f} h ago, cards={sweep['cards']}, "
            f"failures={sweep['failures']}, posts={sweep['posts']}, guard drops={drops}"
        )
        if age_h > MAX_ROUND_AGE_HOURS:
            warnings.append(f"latest round is {age_h:.0f} h old (> {MAX_ROUND_AGE_HOURS})")
        if sweep["cards"] < MIN_CARDS or sweep["failures"]:
            warnings.append(f"round had {sweep['cards']} cards, {sweep['failures']} failures")

        posts = _round_posts(v1, started)
        clock = sum(1 for p in posts if opens_with_time(_text(p)))
        lines.append(f"posts this round: {len(posts)}, opening on the clock: {clock}")
        if posts and clock / len(posts) > MAX_CLOCK_SHARE:
            warnings.append(f"{clock}/{len(posts)} posts open on the clock")

        repeats = _repeats(v1, posts)
        top = ", ".join(f"{u} {s:.2f}" for s, u in repeats[:5])
        lines.append(f"self-repetition, top 5 (lexical vs previous 3): {top or 'none'}")
        over = [u for s, u in repeats if s >= DEFAULT_POST_LEXICAL_THRESHOLD]
        if over:
            warnings.append(f"repeated a recent post: {', '.join(over)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only health check of the live site.")
    parser.add_argument("--api", default=API)
    parser.add_argument("--web", default=WEB)
    args = parser.parse_args(argv)
    v1 = f"{args.api.rstrip('/')}/api/v1"
    warnings: list[str] = []
    lines: list[str] = []

    web = _status(args.web)
    lines.append(f"web {args.web}: HTTP {web}")
    if web != "200":
        warnings.append(f"web answered HTTP {web}")
    try:
        health = _get(f"{args.api.rstrip('/')}/health")
        rounds = _get(f"{v1}/agents/rounds")["data"]["rounds"]
    except _READ_ERRORS as exc:
        for line in lines:
            print(line)
        print(f"WARN API unreadable: {exc}")
        return 2
    lines.append(f"api: status={health.get('status')} db={health.get('db')}")
    if health.get("status") != "ok" or health.get("db") != "ok":
        warnings.append("API health is not ok")

    try:
        _check_round(v1, rounds, lines, warnings)
    except _READ_ERRORS as exc:
        warnings.append(f"round details unreadable: {exc}")

    for line in lines:
        print(line)
    for warning in warnings:
        print(f"WARN {warning}")
    if not warnings:
        print("OK")
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
