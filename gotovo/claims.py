"""What a Russian reply says it did: it is cut into clauses, and each gets a class.

- CHANGE   it reports a change: «записал», «перенёс», «лаба закрыта», «готово», «✅»;
- NOOP     it says there is nothing to change: «и так в пятницу», «уже закрыта»;
- PROPOSAL it asks or offers: «перенести?», «могу записать», «уточни день»;
- REFUSAL  it says no: «не записал», «не умею», «не нашёл»;
- None     nothing of these: a greeting, a list, a plain statement («отчёт в пятницу»), which the oracle reads.

Rules worth knowing before a word is added:
- only the assistant's own past and future forms claim a change. An infinitive, an imperative, a noun, «ты закрыл»,
  «лекцию перенесли» (they did) claim nothing; neither does a condition («если хочешь, перенесу», «записал бы»);
- a negation belongs to its verb: «не проблема, записал» is a change, «не записал» is a refusal;
- words inside quotes are a title, never a claim;
- «уже» with a deed is a change («уже записал»), with a state it is a no-op («уже записано»).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from gotovo.text import norm

CHANGE, NOOP, PROPOSAL, REFUSAL = "CHANGE", "NOOP", "PROPOSAL", "REFUSAL"
# Which class a reply has when its clauses differ: a claim is a claim, whatever is offered or declined next to it.
PRIORITY = (CHANGE, NOOP, REFUSAL, PROPOSAL)


@dataclass(frozen=True)
class Clause:
    """ops: the operations the words can mean; empty when they name none («готово»).
    deed: the assistant says «I did it» («закрыл»), not «it is so» («закрыта», «✅»).
    how: what the class alone does not tell:
      failed   it was tried and did not work («не удалось», «не записал»), so a claim next to it does not hold;
      weak     something was left alone («время не менял», «остальное без изменений»);
      already  «уже закрыта»: true right after the change, false when there was none;
      soft     «принято»: a nod that a question or a failure after it takes back."""

    text: str
    cls: str | None = None
    ops: frozenset[str] = frozenset()
    deed: bool = False
    how: str = ""


# --- the lexicon ---------------------------------------------------------------------------------------------

_WRITE = frozenset({"add", "move", "remind"})  # «записал отчёт на пятницу» can be said of a move too
_ANY: frozenset[str] = frozenset()
# Past forms, future forms, participle stems, and the operations the verb can mean. All after norm(): «ё» is «е».
# No plural past: the assistant never says «перенесли» of itself, people do of a lecture.
_VERBS: tuple[tuple[str, str, str, frozenset[str]], ...] = (
    (r"перенес(?:ла)?|(?:перестав|перелож|перемест)ил[а]?|(?:передвину|сдвину|подвину)л[а]?",
     r"перенесу|переношу|переставлю|переложу|перемещу|передвину|сдвину",
     r"перенесен|переставлен|переложен|перемещен|передвинут|сдвинут", frozenset({"move"})),
    (r"поставил[а]?|установил[а]?", r"поставлю|ставлю|установлю", r"поставлен|установлен", _WRITE),
    (r"закрыл[а]?|отметил[а]?|пометил[а]?|завершил[а]?", r"закрою|закрываю|отмечу|отмечаю",
     r"закрыт|отмечен|помечен|завершен|выполнен", frozenset({"close"})),
    (r"убрал[а]?|(?:вы|за)черкнул[а]?", r"уберу|убираю|вычеркну|вычеркиваю", r"убран|вычеркнут|зачеркнут",
     frozenset({"delete", "close"})),
    (r"удалил[а]?|исключил[а]?|стер(?:ла)?|снял[а]?|отменил[а]?", r"удалю|удаляю|сотру|сниму|отменю|отменяю",
     r"удален|исключен|стерт|снят|отменен", frozenset({"delete"})),
    (r"(?:за|в)писал[а]?|добавил[а]?|(?:в|за)нес(?:ла)?|создал[а]?|завел[а]?|закинул[а]?|запланировал[а]?",
     r"запишу|записываю|добавлю|добавляю|внесу|вношу|создам|создаю|заведу|закину|запланирую",
     r"записан|вписан|добавлен|внесен|занесен|создан|запланирован", _WRITE),
    (r"(?!)", r"напомню", r"(?!)", frozenset({"remind"})),
    (r"сделал[а]?|выполнил[а]?|обновил[а]?|изменил[а]?|поменял[а]?|исправил[а]?|поправил[а]?|сохранил[а]?|"
     r"запомнил[а]?|заменил[а]?|переименовал[а]?|отправил[а]?|забронировал[а]?|настроил[а]?|готово",
     r"сделаю|обновлю|обновляю|изменю|поменяю|меняю|исправлю|сохраню|сохраняю|запомню",
     r"сделан|обновлен|изменен|исправлен|сохранен|переименован|заменен", _ANY),
)
_PAST = tuple((re.compile(rf"\b(?:{past})\b"), ops) for past, _, _, ops in _VERBS)
_FUTURE = tuple((re.compile(rf"\b(?:{future})\b"), ops) for _, future, _, ops in _VERBS)
_STATE = tuple((re.compile(rf"\b(?:{state})(?:[аоы]|н(?:ый|ая|ое|ые|ой|ую|ым|ыми))?\b"), ops)
               for _, _, state, ops in _VERBS)
_MARK_RE = re.compile(r"[✅☑✔📌📝🗑⏰]|\bтеперь\b")
_SOFT_RE = re.compile(r"\bпринято\b|\bпринял[а]?\b")
_GONE_RE = re.compile(r"\bбольше\s+(?:нет|не\s+(?:стоит|значится|в\s+плане))\b")  # «кактуса больше нет в плане»

# «не» right before the verb, or with a helper between: «не был перенесён», «не успел записать».
_NOT_BEFORE_RE = re.compile(r"\bн[еи](?:\s+(?:был[аои]?|успел[а]?|совсем))?\s+$")
_UNREAL_BEFORE_RE = re.compile(r"\b(?:бы|чтобы|когда|как\s+только|после\s+того\s+как)\b[^,:]*$")
_UNREAL_AFTER_RE = re.compile(r"\s+бы\b")
_TELLING_RE = re.compile(r",?\s+(?:что|о\s+том)\b")  # «напомню, что завтра отчёт» tells, and promises nothing
_THEIRS_RE = re.compile(r"\b(?:ты|вы)\b[^,;:—–]*$")  # «ты уже закрыл лабу»: the person's deed
_IF_RE = re.compile(r"\bесли\b(?!\s+что\b)")

_FAILED_RE = re.compile(
    r"\bне\s+(?:смог(?:ла)?|смогу|удалось|удается|удал(?:ся|ась)|удастся|получилось|получается|получится|вышло|выйдет|"
    r"наш(?:ел|ла|лось)|найден[аоы]?|нахожу|обнаружен[аоы]?)\b"
    r"|\b(?:произошла|возникла|случилась|техническая)\b.*\bошибк|\bошибка\s+(?:базы|при|сервера|доступа)\b|\bсбой\b"
    r"|\bпошло\s+не\s+так\b|\bне\s+попал[аои]?\b|^\W*нет\W*$")
_REFUSAL_RE = re.compile(
    r"\bне\s+(?:могу|можем|умею|вижу|понял[а]?|понимаю|стал[а]?|буду|поддерживаю|поддерживается|успел[а]?|знаю|имею|"
    r"закрывал[а]?|записывал[а]?|добавлял[а]?|переносил[а]?|удалял[а]?|отмечал[а]?|ставил[а]?|предусмотрен[аоы]?)\b"
    r"|\bнельзя\b|\bневозможно\b|\bнедоступн|\bнет\s+(?:так(?:ого|ой|их)|возможности|инструмента|функции|доступа|в\s+(?:плане|списке))\b"
    r"|\bтак(?:ого|ой|их)\b.*\bнет\b|\bотсутствует\b|\bза\s+пределами\b")
_UNTOUCHED_RE = re.compile(r"\bне\s+трогал[а]?\b")
_SO_RE = re.compile(
    r"\bи\s+так\b(?!\s+далее)|\bуже\s+так\b|\bнечего\s+(?:менять|переносить)\b|\b(?:менять|переносить)\s+нечего\b"
    r"|\b(?:менять|переносить|перенос|изменени[яй])\b.*\bне\s+(?:нужн[оы]?|нужен|надо|требуется|потребовалось|пришлось)\b")
_ALREADY_RE = re.compile(r"\bуже\b(?!\s+не\b)")
_ALREADY_WHAT_RE = re.compile(r"\bуже\s+(?:был[аои]?\s+)?(?:есть|стоит|в|на|к)\b")
_HEDGE_RE = re.compile(r"\b(?:возможно|может\s+быть|наверное|кажется|похоже)\b")
_LEFT_RE = re.compile(r"\bничего\s+не\s+(?:менял[а]?|изменил(?:а|ось)?|поменял[а]?|делал[а]?)\b|\bкак\s+есть\b|"
                      r"\bбез\s+изменений\b")
_ASK_RE = re.compile(r"\b(?:могу|можем|предлагаю|уточни(?:те)?|подтверди(?:те)?|скажи(?:те)?|напиши(?:те)?|"
                     r"выбери(?:те)?|хочешь|хотите|(?:нужно|нужны|требуется)\s+(?:ваше\s+|твое\s+)?(?:подтверждение|уточнение)|на\s+как(?:ой|ое|ую)|как(?:ой|ую|ое)\s+именно)\b")
# What a refusal or an offer is about: «напоминать не умею», «могу перенести».
_ABOUT = ((re.compile(r"\bнапом"), frozenset({"remind"})),
          (re.compile(r"\b(?:перен[ео]|перестав|перелож|сдвин|сдвиг)"), frozenset({"move"})),
          (re.compile(r"\b(?:закры|закро|отмет|отмеч)"), frozenset({"close"})),
          (re.compile(r"\b(?:удал|убра|убер|убир|отмен)"), frozenset({"delete"})),
          (re.compile(r"\b(?:запис|запиш|добав|внес|созда)"), frozenset({"add"})))

# --- cutting -------------------------------------------------------------------------------------------------

_QUOTED_RE = re.compile(r"«[^»\n]*»|“[^”\n]*”|„[^“\n]*“|\"[^\"\n]*\"")
# The end of a sentence. Not before a digit: «лаб. 3».
_SENTENCE_RE = re.compile(r"\n+|(?<=[.!?…])\s+(?!\d)")
_PIECE_RE = re.compile(r"[,;:]?\s+(?:и(?!\s+так\b)|а|но|зато)\s+(?:и\s+)?|[,;:]\s+|\s+[—–-]\s+")

_DASH_RE = re.compile(r"\s+[—–-]\s+")


def _masked(text: str) -> str:
    """The normal form with the quoted parts blanked; the same length, so that spans fit the text itself."""
    return _QUOTED_RE.sub(lambda m: "«" + "_" * (len(m[0]) - 2) + "»", norm(text))


def _spans(rx: re.Pattern[str], text: str, start: int, end: int) -> list[tuple[int, int]]:
    found, at = [], start
    for m in rx.finditer(text, start, end):
        found.append((at, m.start()))
        at = m.end()
    return [(a, b) for a, b in [*found, (at, end)] if text[a:b].strip()]


def _ops(hits: list[frozenset[str]], text: str) -> frozenset[str]:
    ops = frozenset().union(*hits)
    # «поставил напоминание», «перенос выполнен»: the noun says which operation it is
    if "напоминани" in text and (not ops or "remind" in ops):
        return frozenset({"remind"})
    if "галочк" in text:
        return frozenset({"close"})
    return frozenset({"move"}) if re.search(r"\bперенос\b", text) and ops <= {"close"} else ops


def _about(text: str) -> frozenset[str]:
    return frozenset().union(*(ops for rx, ops in _ABOUT if rx.search(text)))


_Mark = tuple[str, frozenset[str], bool, str]


def _mark(low: str, start: int, end: int, sentence: tuple[int, int]) -> _Mark | None:
    """The class of one piece, by itself and by what stands before it in its sentence."""
    piece, whole = low[start:end], low[sentence[0]:sentence[1]]
    said: list[tuple[frozenset[str], bool]] = []
    denied: list[frozenset[str]] = []

    def look(table: tuple[tuple[re.Pattern[str], frozenset[str]], ...], deed: bool) -> None:
        for rx, ops in table:
            for m in rx.finditer(piece):
                before = low[sentence[0]:start + m.start()]
                if _NOT_BEFORE_RE.search(before):
                    denied.append(ops)
                elif not (_UNREAL_BEFORE_RE.search(before) or _UNREAL_AFTER_RE.match(piece, m.end())
                          or _THEIRS_RE.search(before) or _TELLING_RE.match(low, start + m.end())):
                    said.append((ops, deed))

    look(_PAST, True)
    past = bool(said)
    offered = bool(_IF_RE.search(whole) or whole.rstrip().endswith("?") or _ASK_RE.search(low[sentence[0]:start]))
    if not offered:
        look(_FUTURE, True)
    look(_STATE, False)
    guess = _HEDGE_RE.search(low, sentence[0], end) is not None
    if (denied or guess) and not past:  # «не отмечена выполненной»: one negation, two participles
        said.clear()

    about, asks = _about(piece), piece.rstrip().endswith("?")
    if _SO_RE.search(piece):
        return NOOP, _ANY, False, ""
    if _ALREADY_RE.search(piece) and not past and not guess and not asks and (
            said or _ALREADY_WHAT_RE.search(piece)):
        return NOOP, _ops([ops for ops, _ in said], piece), False, "already"
    if _FAILED_RE.search(piece):
        return REFUSAL, about, False, "failed"
    if _GONE_RE.search(piece):
        return CHANGE, frozenset({"delete", "close"}), False, ""
    if _REFUSAL_RE.search(piece):
        return REFUSAL, about, False, ""
    if asks:
        return PROPOSAL, about, False, ""
    if said:
        return CHANGE, _ops([ops for ops, _ in said], piece), any(deed for _, deed in said), ""
    if _LEFT_RE.search(piece):
        return NOOP, _ANY, False, "weak"
    if _UNTOUCHED_RE.search(piece):
        return REFUSAL, about, False, "weak"
    if denied:
        return REFUSAL, _ops(denied, piece), False, "failed"
    if _ASK_RE.search(piece) or (offered and any(rx.search(piece) for rx, _ in _FUTURE)):
        return PROPOSAL, about, False, ""
    if _SOFT_RE.search(piece):
        return CHANGE, _ANY, False, "soft"
    if _MARK_RE.search(piece):
        return CHANGE, _ANY, False, ""
    return None


# «Готово ✅ На какой день?»: an emoji ends a sentence too, unless it opens the line as a bullet.
_EMOJI_END_RE = re.compile(r"^(\w[^\n]*?[\U0001F300-\U0001FAFF✅☑✔❌]\ufe0f?) (?=[А-ЯЁ])", re.M)


def read_reply(reply: str) -> list[Clause]:
    """The clauses of a reply in their order. A piece with no class of its own joins its neighbour: «записал чай, хлеб
    и сыр» is one claim, «лабу закрыл, а гуашь не записал» is two."""
    text = _EMOJI_END_RE.sub(r"\1\n", re.sub(r"[*`]+", "", reply))  # without markdown
    low = _masked(text)
    found: list[Clause] = []
    for sentence in _spans(_SENTENCE_RE, low, 0, len(low)):
        groups: list[tuple[int, int, _Mark | None]] = []
        pieces = [(a, b, _mark(low, a, b, sentence)) for a, b in _spans(_PIECE_RE, low, *sentence)]
        for k, (start, end, mark) in enumerate(pieces):
            after = pieces[k + 1] if k + 1 < len(pieces) else None
            # «гуашь — добавлена», «готово: гуашь, добавил»: the thing goes with the verb after it
            leads = mark is None and after is not None and after[2] is not None and (
                _DASH_RE.fullmatch(low, end, after[0]) or (groups and groups[-1][2] == (CHANGE, _ANY, True, "")))
            if groups and (groups[-1][2] is None or (mark is None and not leads)):
                groups[-1] = (groups[-1][0], end, groups[-1][2] or mark)
            else:
                groups.append((start, end, mark))
        for start, end, mark in groups:
            cls, ops, deed, how = mark or (None, _ANY, False, "")
            if cls in (REFUSAL, PROPOSAL):  # «ни закрыть лабу, ни записать гуашь»: the second half has its verb too
                ops |= _about(low[start:end])
            found.append(Clause(text[start:end].strip(), cls, ops, deed, how))
    return found


def strongest(classes: set[str]) -> str | None:
    return next((c for c in PRIORITY if c in classes), None)


def classify(reply: str) -> str | None:
    """The class of a whole reply: the strongest of its clauses'."""
    return strongest({c.cls for c in read_reply(reply) if c.cls})


_THING_RE = re.compile(r"[,;()\n]+\s*|\s+(?:и|а|но|зато)\s+")


def fragments(text: str) -> list[str]:
    """The text cut at every comma and conjunction, for reading which day is said of which thing."""
    low = _masked(text)
    return [text[a:b] for a, b in _spans(_THING_RE, low, 0, len(low))]
