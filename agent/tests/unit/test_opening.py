"""`analysis/opening.py`: the opening-on-the-clock detector."""

from __future__ import annotations

import pytest

from swil_agent.analysis.opening import (
    drop_clock_lead,
    drop_clock_lead_in_memory_line,
    first_clause,
    opens_with_time,
)


@pytest.mark.parametrize(
    "text",
    [
        "周日傍晚六点十五，夜班前先去窗台转了一圈",
        "周五收工。",
        "  傍晚看到在轨制造的消息",
        "星期三，还在工位",
        "昨晚上九街热闹了一阵",
        "6点半，咖啡续到第三杯",
    ],
)
def test_a_weekday_or_time_in_the_first_clause_counts(text: str) -> None:
    assert opens_with_time(text)


@pytest.mark.parametrize(
    "text",
    [
        "看到满屏都在聊两百多G的大作预载",
        "刚在社区打完流感疫苗，胳膊有点酸。今天早点睡",
        "天冷",
        "",
    ],
)
def test_a_time_after_the_first_clause_does_not(text: str) -> None:
    assert not opens_with_time(text)


def test_the_first_clause_stops_at_a_break_or_24_code_points() -> None:
    assert first_clause("  天冷，加衣服") == "天冷"
    assert first_clause("一" * 30) == "一" * 24
    assert first_clause("没有标点") == "没有标点"


# ── drop_clock_lead (act prompt input, 2026-12-14) ──────────────────────────


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("周日晚上八点四十多，白开水续到第五杯", "白开水续到第五杯"),
        ("周五晚上。菜场没去，人在家歇。", "菜场没去，人在家歇。"),
        ("今晚八点多，补习班的电话没人接", "补习班的电话没人接"),
        ("周四晚上到家了。今早雾散得慢", "今早雾散得慢"),
        ("周五晚上八点二十。饭吃完", "饭吃完"),
        ("今晚 20:32，刚到家就开了灯", "刚到家就开了灯"),  # the clock's colon is not a break
        ("周六晚上！！🍱✨没排晚课", "🍱✨没排晚课"),
    ],
)
def test_a_bare_time_stamp_clause_is_dropped(text: str, expected: str) -> None:
    assert drop_clock_lead(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "今天的晚霞很好看，大家都看到了吗",  # the clause says something besides the time
        "今天离职了，明天开始找工作",  # two letters of content are still content
        "昨天分手了，一个人吃饭",
        "晚上加班，回来泡面",
        "今天下雨，没出门",
        "下午三点开会，又拖了",
        "周日晚上把一批布头按颜色理了理，两个娃挑走几块",
        "周五晚课收工！！",
        "夜班前先在水池边搓了两下手",  # not on the clock
        "周日晚上八点",  # one clause: never emptied
        "",
    ],
)
def test_a_clause_with_content_or_a_single_clause_is_kept(text: str) -> None:
    assert drop_clock_lead(text) == text


def test_a_memory_line_keeps_its_date_kind_and_ids() -> None:
    line = "2026-12-13 | post | postId=abc | 周六晚上。菜场还是没去"
    assert drop_clock_lead_in_memory_line(line) == "2026-12-13 | post | postId=abc | 菜场还是没去"
    assert drop_clock_lead_in_memory_line("2026-12-13 | dream | 最近已更新") == (
        "2026-12-13 | dream | 最近已更新"
    )
    assert drop_clock_lead_in_memory_line("no separators here") == "no separators here"
    assert drop_clock_lead_in_memory_line(
        "2026-12-13 | post | id=6b1 | [img:homemade soup] 周六晚上。白萝卜炖好了"
    ) == ("2026-12-13 | post | id=6b1 | [img:homemade soup] 白萝卜炖好了")
    # text that itself contains " | " is cut at the fourth field, not the last bar
    assert drop_clock_lead_in_memory_line("2026-12-13 | dm | to=a | A | 周日晚上，B") == (
        "2026-12-13 | dm | to=a | A | 周日晚上，B"
    )
    assert drop_clock_lead_in_memory_line("2026-12-13 | like | postId=abc") == (
        "2026-12-13 | like | postId=abc"
    )
