"""The invented things of the plans: study papers, meetings and errands. No real person, course or place.

A key must fit every form and spelling of its word: «окн» misses «окон», «риелтор» misses «риэлтор».
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class Thing:
    """title: as the plan has it. acc: after «перенеси». short: the least that still names it in its plan.
    past: how the person says it is done. deed: how one asks to write it down («сдать лабу по фонетике»)."""

    title: str
    acc: str
    short: str
    keys: tuple[str, ...]
    past: str | None = None
    deed: str | None = None


# nominative, accusative, key
_PAPERS = (("лаба", "лабу", "лаб"), ("отчёт", "отчёт", "отчет"), ("реферат", "реферат", "реферат"),
           ("эссе", "эссе", "эссе"), ("конспект", "конспект", "конспект"), ("доклад", "доклад", "доклад"),
           ("презентация", "презентацию", "презентац"), ("чертёж", "чертёж", "чертеж"),
           ("курсовая", "курсовую", "курсов"))
_SUBJECTS = (("ботанике", "ботаник"), ("вулканологии", "вулканолог"), ("картографии", "картограф"),
             ("акустике", "акустик"), ("минералогии", "минералог"), ("гидрологии", "гидролог"),
             ("этнографии", "этнограф"), ("фонетике", "фонетик"), ("геральдике", "геральдик"),
             ("истории театра", "театр"), ("теории музыки", "музык"), ("кристаллографии", "кристаллограф"))
# nominative, accusative, key
_MEETINGS = (("созвон с редактором", "созвон с редактором", "редактор"),
             ("примерка костюма", "примерку костюма", "костюм"),
             ("приём у окулиста", "приём у окулиста", "окулист"),
             ("тренировка по скалолазанию", "тренировку по скалолазанию", "скалолаз"),
             ("репетиция хора", "репетицию хора", "репетиц"),
             ("встреча с архитектором", "встречу с архитектором", "архитектор"),
             ("собрание шахматного клуба", "собрание шахматного клуба", "шахмат"),
             ("экскурсия в планетарий", "экскурсию в планетарий", "планетари"))
# infinitive, past, object, key
_ERRANDS = (("купить", "купил", "лампочки", "лампоч"), ("полить", "полил", "кактус", "кактус"),
            ("забрать", "забрал", "посылку", "посылк"), ("вернуть", "вернул", "атлас в библиотеку", "атлас"),
            ("починить", "починил", "велосипед", "велосипед"), ("постирать", "постирал", "шторы", "штор"),
            ("купить", "купил", "гуашь", "гуаш"), ("разморозить", "разморозил", "холодильник", "холодильник"),
            ("заклеить", "заклеил", "палатку", "палатк"), ("распечатать", "распечатал", "билеты", "билет"),
            ("подстричь", "подстриг", "пуделя", "пудел"), ("сварить", "сварил", "варенье", "варень"),
            ("пересадить", "пересадил", "фикус", "фикус"), ("наточить", "наточил", "ножи", "нож"),
            ("собрать", "собрал", "рюкзак", "рюкзак"), ("отнести", "отнёс", "зонт в ремонт", "зонт"),
            ("заказать", "заказал", "торт", "торт"), ("оплатить", "оплатил", "интернет", "интернет"))


class Deck:
    """Things without repeats: each paper, subject, meeting and errand comes up at most once in a task, so that a
    word of the message always means one thing."""

    def __init__(self, rng: Random) -> None:
        def shuffled(cards: tuple) -> list:
            return rng.sample(cards, len(cards))

        self._papers, self._subjects = shuffled(_PAPERS), shuffled(_SUBJECTS)
        self._meetings, self._errands = shuffled(_MEETINGS), shuffled(_ERRANDS)

    def left(self) -> list[Callable[[], Thing]]:
        """The kinds that still have cards."""
        kinds = ((self._papers, self.paper), (self._meetings, self.meeting), (self._errands, self.errand))
        return [draw for cards, draw in kinds if cards]

    def paper(self) -> Thing:
        (name, acc, key), (subject, subject_key) = self._papers.pop(), self._subjects.pop()
        full = f"{acc} по {subject}"
        return Thing(f"{name} по {subject}", full, acc, (key, subject_key), f"сдал {full}", f"сдать {full}")

    def meeting(self) -> Thing:
        name, acc, key = self._meetings.pop()
        return Thing(name, acc, acc, (key,))

    def errand(self) -> Thing:
        verb, past, what, key = self._errands.pop()
        return Thing(f"{verb} {what}", f"«{verb} {what}»", f"«{verb} {what}»", (key,), f"{past} {what}",
                     f"{verb} {what}")
