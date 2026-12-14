"""Does a post open on the clock?

Era 3's v1 posts converged on one opening: 140 of the first 143 put a weekday
or a time of day in their first clause ("周日傍晚六点十五 ..."), in every arm.
The cause was the prompt (a minute-precise "now" line leading the material),
not the personas, so this is measured, never instructed: the prompt says
nothing about how to open a post. `prompt-ab` reports the rate per arm and
version; it is not part of any verdict.

By round 12 the template lived in the material itself (amendment 4: the feed,
each account's memory and 最近), so from 2026-12-14 the act prompt shows other
posts, comments and memory lines without a leading clock clause
(`drop_clock_lead`). It removes an input; the prompt still says nothing about
how to write (docs/13-observation-lab.md, 2026-12-14).
"""

from __future__ import annotations

import re
from typing import Final

_TIME_TOKEN: Final = re.compile(
    r"周[一二三四五六日天末]|星期[一二三四五六日天]|礼拜[一二三四五六日天]|工作日"
    r"|今天|今儿|今早|今晚|昨[天晚夜]|早上|清早|凌晨|上午|中午|下午|傍晚|晚上|夜里|半夜|深夜"
    r"|[0-9一二三四五六七八九十两]+点"
)
_CLAUSE_END: Final = re.compile(r"[，,。！？!?；;：:\n]")
_CLAUSE_CAP: Final = 24


def first_clause(text: str) -> str:
    """The text up to its first clause break, at most 24 code points."""
    stripped = text.strip()
    match = _CLAUSE_END.search(stripped)
    head = stripped[: match.start()] if match else stripped
    return head[:_CLAUSE_CAP]


def opens_with_time(text: str) -> bool:
    """True when the first clause names a weekday or a time of day."""
    return bool(_TIME_TOKEN.search(first_clause(text)))


_CLOCK_FILLER: Final = re.compile(
    r"[0-9零一二三四五六七八九十两]+分?|多|过|半|刻|左右|时候|刚刚|刚|才|还|又|了|的|都"
    r"|已经|快|到家|这会儿|现在|正"
)
_STAMP_CLAUSE_END: Final = re.compile(r"[，,。！？!?；;：\n]|:(?!\d)")
"""`_CLAUSE_END` minus the colon of a clock ("20:32"), which is not a break.
`first_clause` keeps its own set: it is the measuring instrument."""

_IMAGE_TAG: Final = re.compile(r"^\[img:[^\]]*\]\s*")
"""The image tag a `post` memory line puts before its text (`act/memory_log.py`)."""

_BODY_KINDS: Final = frozenset({"post", "comment", "dm"})
"""Memory kinds whose fourth field is text someone wrote."""


def _is_bare_stamp(clause: str) -> bool:
    """True when nothing but time tokens and fillers is left: "今天离职了" keeps
    "离职" and is not a stamp."""
    rest = _CLOCK_FILLER.sub("", _TIME_TOKEN.sub("", clause))
    return not any(ch.isalnum() for ch in rest)


def drop_clock_lead(text: str) -> str:
    """`text` without its first clause when that clause is only a time stamp.

    "周日晚上八点四十多" plus a comma and "白开水续到第五杯" becomes the second
    clause alone. A first clause that says something besides the time
    ("今天的晚霞很好看") is kept, as is a text that is one clause, so no content
    is lost and nothing is ever emptied.
    """
    stripped = text.strip()
    if not opens_with_time(stripped):
        return text
    match = _STAMP_CLAUSE_END.search(stripped)
    if match is None or not _is_bare_stamp(stripped[: match.start()]):
        return text
    rest = stripped[match.end() :].lstrip(" \u3000，,。！？!?；;：:\n")
    return rest or text


def drop_clock_lead_in_memory_line(line: str) -> str:
    """A `memory.md` line with `drop_clock_lead` applied to its text.

    Only `post`, `comment` and `dm` lines carry text, always as the fourth
    field (date | kind | ids | text), which may itself contain " | ". A post's
    leading `[img:topic]` tag is kept in front of the stripped text.
    """
    parts = line.split(" | ", 3)
    if len(parts) != 4 or parts[1] not in _BODY_KINDS:
        return line
    body = parts[3]
    tag = _IMAGE_TAG.match(body)
    prefix = tag.group(0) if tag else ""
    parts[3] = prefix + drop_clock_lead(body[len(prefix) :])
    return " | ".join(parts)
