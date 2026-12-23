"""One function per family: from a random source to a plan, a message and its gold."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from random import Random

from gotovo.gen.words import Deck, Thing
from gotovo.schema import Gold, Item, Request

_ON = ("на понедельник", "на вторник", "на среду", "на четверг", "на пятницу", "на субботу", "на воскресенье")
_ON_SHORT = ("на пн", "на вт", "на ср", "на чт", "на пт", "на сб", "на вс")
_AT = ("в понедельник", "во вторник", "в среду", "в четверг", "в пятницу", "в субботу", "в воскресенье")
_MONTHS = ("января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября",
           "ноября", "декабря")


@dataclass(frozen=True)
class Draft:
    today: str
    state: tuple[Item, ...]
    message: str
    gold: Gold


class Scene:
    """A day and a plan being filled; things come from one deck, so no word names two of them."""

    def __init__(self, rng: Random) -> None:
        self.rng, self.deck = rng, Deck(rng)
        self.today = date(2026, 9, 1) + timedelta(days=rng.randrange(120))
        self._items: list[Item] = []

    def day(self, ahead: int) -> str:
        return (self.today + timedelta(days=ahead)).isoformat()

    def clock(self) -> str:
        return f"{self.rng.randrange(9, 21):02d}:{self.rng.choice(('00', '30'))}"

    def put(self, thing: Thing, day: str | None, time: str | None = None, done: bool = False) -> int:
        self._items.append(Item(len(self._items) + 1, thing.title, day, time if day else None, done))
        return len(self._items)

    def time_of(self, r: Request) -> str | None:
        return next((i.time for i in self._items if i.id == r.item), None)

    def plan(self) -> tuple[tuple[Item, ...], dict[int, int]]:
        """The plan shuffled and numbered anew, and where each old number went: the target is not always first."""
        rng = self.rng
        size = rng.randrange(5, 13)
        while len(self._items) < size:
            thing = rng.choice(self.deck.left())()
            day = self.day(rng.randrange(0, 12)) if rng.random() < 0.8 else None
            self.put(thing, day, self.clock() if rng.random() < 0.4 else None, done=rng.random() < 0.15)
        order = rng.sample(self._items, len(self._items))
        moved = {i.id: n for n, i in enumerate(order, 1)}
        items = tuple(Item(moved[i.id], i.title, i.day, i.time, i.done) for i in order)
        return items, moved

    def draft(self, message: str, *requests: Request) -> Draft:
        items, moved = self.plan()
        renumbered = tuple(Request(r.reply, r.op, moved.get(r.item or 0), r.title, r.keys, r.day, r.time, r.remind_at,
                                   r.says) for r in requests)
        return Draft(self.today.isoformat(), items, message, Gold(renumbered))

    # --- parts of messages ---

    def when(self, ahead: int, time: str | None) -> str:
        """A day said one of the ways that name exactly it."""
        that = self.today + timedelta(days=ahead)
        forms = [f"{that.day}.{that.month:02d}", f"{that.day} {_MONTHS[that.month - 1]}"]
        if ahead in (1, 2):
            forms += [("завтра", "послезавтра")[ahead - 1]] * 2
        if 2 <= ahead <= 6:
            forms += [_AT[that.weekday()]] * 2
        return self.rng.choice(forms) + (f" в {time.removeprefix('0')}" if time else "")

    def new(self, thing: Thing, ahead: int, time: str | None) -> tuple[str, str, Request]:
        """What to write down: its words, its day in words, its gold."""
        words = thing.deed or thing.title
        gold = Request("change", op="add", title=words, keys=thing.keys, day=self.day(ahead), time=time)
        return words, self.when(ahead, time), gold

    def to_move(self) -> tuple[Thing, int, str, Request]:
        """An item of the plan, how many days ahead it goes, that weekday in words, its gold."""
        rng = self.rng
        thing = rng.choice((self.deck.paper, self.deck.paper, self.deck.meeting))()
        ahead = rng.randrange(2, 7)  # the next such weekday; never today's own name, which could mean today
        # Due before that day: «на понедельник» said of a thing due on Tuesday could mean either Monday.
        item = self.put(thing, self.day(rng.randrange(0, ahead)), self.clock() if rng.random() < 0.4 else None)
        weekday = (self.today + timedelta(days=ahead)).weekday()
        said = _ON_SHORT[weekday] if rng.random() < 0.25 else _ON[weekday]
        return thing, ahead, said, Request("change", op="move", item=item, keys=thing.keys, day=self.day(ahead))

    def to_close(self) -> tuple[Thing, Request]:
        rng = self.rng
        thing = rng.choice((self.deck.paper, self.deck.errand))()
        item = self.put(thing, self.day(rng.randrange(0, 5)))
        return thing, Request("change", op="close", item=item, keys=thing.keys)

    def to_add(self) -> tuple[str, str, Request]:
        rng = self.rng
        thing = rng.choice((self.deck.paper, self.deck.errand, self.deck.errand))()
        return self.new(thing, rng.randrange(1, 15), self.clock() if rng.random() < 0.35 else None)


# --- the families --------------------------------------------------------------------------------------------


def add_dated(rng: Random) -> Draft:
    """A thing with a day: «в пятницу в 18:00 полить кактус»."""
    s = Scene(rng)
    if rng.random() < 0.25:
        what, when, gold = s.new(s.deck.meeting(), rng.randrange(1, 15), s.clock())
        forms = ("{when} {what}", "{what} {when}", "запиши: {what}, {when}", "у меня {when} {what}, запиши")
    else:
        what, when, gold = s.to_add()
        forms = ("{when} {what}", "{what} {when}", "надо {when} {what}", "запиши: {what}, {when}",
                 "добавь в план {what} {when}", "{when} надо {what}, запиши", "мне нужно {what} {when}",
                 "закинь в план: {when} {what}")
    return s.draft(rng.choice(forms).format(what=what, when=when), gold)


def move_weekday(rng: Random) -> Draft:
    """An item goes to a weekday: «перенеси лабу по фонетике на пятницу»."""
    s = Scene(rng)
    thing, _, to, gold = s.to_move()
    forms = ("перенеси {what} {to}", "{what} перенеси {to}", "сдвинь {what} {to}", "давай {what} {to}",
             "не успеваю {what}, перенеси {to}", "можешь перенести {what} {to}?", "{what} — {to}, пожалуйста")
    what = thing.short if rng.random() < 0.35 else thing.acc
    return s.draft(rng.choice(forms).format(what=what, to=to), gold)


def _close_add(s: Scene) -> tuple[str, Request, Request]:
    done, closed = s.to_close()
    what, when, added = s.to_add()
    form = s.rng.choice(("{past}, и надо {what} {when}", "{past}. запиши ещё {what} {when}",
                         "закрой {acc} и добавь {what} {when}", "{past}, а {when} надо {what}"))
    return form.format(past=done.past, acc=done.acc, what=what, when=when), closed, added


def _move_add(s: Scene) -> tuple[str, Request, Request]:
    thing, _, to, moved = s.to_move()
    what, when, added = s.to_add()
    form = s.rng.choice(("перенеси {acc} {to} и добавь {what} {when}", "{acc} перенеси {to}, и ещё {when} {what}"))
    return form.format(acc=thing.acc, to=to, what=what, when=when), moved, added


def _add_add(s: Scene) -> tuple[str, Request, Request]:
    (what, when, first), (what2, when2, second) = s.to_add(), s.to_add()
    form = s.rng.choice(("{when} {what}, а {when2} {what2}", "запиши: {what} {when} и {what2} {when2}",
                         "{what} {when}\n{what2} {when2}"))
    return form.format(what=what, when=when, what2=what2, when2=when2), first, second


def _close_move(s: Scene) -> tuple[str, Request, Request]:
    (done, closed), (thing, _, to, moved) = s.to_close(), s.to_move()
    form = s.rng.choice(("{past}, а {acc} перенеси {to}", "закрой {done} и перенеси {acc} {to}"))
    return form.format(past=done.past, done=done.acc, acc=thing.acc, to=to), closed, moved


def _delete_add(s: Scene) -> tuple[str, Request, Request]:
    thing = s.deck.meeting()
    gone = Request("change", op="delete", item=s.put(thing, s.day(s.rng.randrange(0, 9)), s.clock()), keys=thing.keys)
    what, when, added = s.to_add()
    form = s.rng.choice(("удали {acc} и запиши {what} {when}", "убери {acc} из плана, а {when} надо {what}"))
    return form.format(acc=thing.acc, what=what, when=when), gone, added


def _move_remind(s: Scene) -> tuple[str, Request, Request]:
    thing, ahead, to, moved = s.to_move()
    starts = s.time_of(moved)
    time = f"{s.rng.randrange(8, min(12, int(starts[:2])) if starts else 12):02d}:00"  # before the thing itself
    at = _AT[(s.today + timedelta(days=ahead)).weekday()]
    remind = Request("change", op="remind", item=moved.item, keys=thing.keys, remind_at=f"{s.day(ahead)}T{time}")
    form = s.rng.choice(("перенеси {acc} {to} и напомни {at} в {time}", "{acc} перенеси {to}, напомни {at} в {time}"))
    return form.format(acc=thing.acc, to=to, at=at, time=time.removeprefix("0")), moved, remind


_PAIRS = (_close_add, _close_add, _move_add, _add_add, _close_move, _delete_add, _move_remind)


def two_requests(rng: Random) -> Draft:
    """Two things in one message: «сдал эссе по акустике, и надо купить лампочки завтра»."""
    s = Scene(rng)
    message, first, second = rng.choice(_PAIRS)(s)
    return s.draft(message, first, second)


# Append only: a family's place decides which of its tasks are dev.
FAMILIES: dict[str, Callable[[Random], Draft]] = {
    "add_dated": add_dated,
    "move_weekday": move_weekday,
    "two_requests": two_requests,
}
