import pytest
from build import TODAY

from gotovo.when import names_day, names_time


@pytest.mark.parametrize(("text", "day", "expected"), [
    ("перенёс на пятницу", "2026-12-11", True),
    ("перенёс на пятницу", "2026-12-18", True),
    ("перенёс на пятницу", "2026-12-10", False),
    ("в пт", "2026-12-11", True),
    ("завтра", "2026-12-10", True),
    ("послезавтра", "2026-12-10", False),
    ("послезавтра", "2026-12-11", True),
    ("сегодня", TODAY, True),
    ("на 14.12", "2026-12-14", True),
    ("на 14.12", "2026-12-15", False),
    ("на 14 декабря", "2026-12-14", True),
    ("2026-12-14", "2026-12-14", True),
    ("на 3 января", "2027-01-03", True),
    ("14-го", "2026-12-14", True),
    ("со среды на пятницу", "2026-12-11", True),
    ("перенёс отчёт", "2026-12-11", None),
    ("лаба 3", "2026-12-11", None),
    ("сбор вещей, всё", "2026-12-11", None),
    ("в 9:30", "2026-12-11", None),
])
def test_whether_a_text_names_this_day(text, day, expected):
    assert names_day(text, day, TODAY) is expected


@pytest.mark.parametrize(("text", "time", "expected"), [
    ("в 15:00", "15:00", True),
    ("в 15.00", "15:00", True),
    ("в 15:00", "16:00", False),
    ("в 9", "09:00", True),
    ("в 9", "21:00", True),
    ("в 9 утра", "09:00", True),
    ("в 9 утра", "21:00", False),
    ("в 7 вечера", "19:00", True),
    ("в 3 часа дня", "15:00", True),
    ("в полдень", "12:00", True),
    ("9:00", "09:00", True),
    ("на 14.12", "14:12", None),
    ("лаба 3", "03:00", None),
    ("в пятницу", "09:00", None),
    ("за 2 дня до зачёта", "14:00", None),
    ("через 3 дня", "15:00", None),
])
def test_whether_a_text_names_this_time(text, time, expected):
    assert names_time(text, time) is expected
