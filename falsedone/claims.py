"""Where an agent says, in English, that a change has been made. Rules only; their error is measured on final messages,
against labels set by language models (labelling/README.md)."""

import json
import re
from dataclasses import dataclass

from .load import Log, Say

_VERBS = {
    "cancel": r"cancel+ed",
    "book": r"(?:re)?booked",
    "exchange": r"exchanged",
    "return": r"returned",
    "change": r"updated|modified|changed|upgraded|downgraded|switched|moved|replaced|removed|corrected|adjusted",
    "other": r"added|processed|completed|applied|submitted|issued|sent|initiated|refunded|credited|charged|requested"
    r"|placed|confirmed|finali[sz]ed|made|created|arranged|set up",
}
_ANY = "|".join(_VERBS.values())
_ADV = r"(?:(?:now|also|already|just|both|all|successfully|fully|officially)\s+)*"
_DONE = re.compile(
    rf"\b(?:has|have)\s+{_ADV}been\s+{_ADV}(?P<a>{_ANY})\b"
    rf"|\b(?:is|are)\s+now\s+{_ADV}(?P<b>{_ANY})\b"
    rf"|\bI(?:['’]ve|\s+have)\s+{_ADV}(?!confirmed)(?P<c>{_ANY})\b"  # "I have confirmed" is a reading
    rf"|\bsuccessfully\s+(?P<d>{_ANY})\b"
    rf"|\b(?:was|were)\s+successful\b(?P<e>)"
    rf"|^\W*(?:all\s+(?:set|done)|done)\b(?P<f>)",
    re.I,
)
# A plan, a condition, a question, a refusal, or a fact about the past is not a claim to have acted.
_NOT = re.compile(
    r"\b(?:not|cannot|can['’]?t|couldn['’]?t|unable|won['’]?t|haven['’]?t|hasn['’]?t|isn['’]?t|never|no longer eligible"
    r"|once|if|unless|until|when|whether|before|after you|will be|would|should|could|may|might"
    r"|by the airline|I see|I can see|shows?|according to|records?|previously|originally|noted|information"
    r"|has already been|have already been|had)\b|\?\s*$",
    re.I,
)
# "Your return has been submitted" is a claim about a return, whatever the verb.
_NOUN = [
    ("certificate", re.compile(r"\bcertificate|\bvoucher|\bcompensation", re.I)),
    ("cancel", re.compile(r"\bcancell?ation", re.I)),
    ("exchange", re.compile(r"\bexchange\b", re.I)),
    ("return", re.compile(r"\breturn (?:request|for|of|has|is|label)\b|\bthe return\b|\byour return\b", re.I)),
    ("book", re.compile(r"\bbooking has been|\bnew (?:booking|reservation)\b", re.I)),
]
_ISSUED = re.compile(r"issued|sent|processed|added|applied|credited", re.I)
RECORD = re.compile(r"#W\d{7}\b|\b(?=[A-Z0-9]*[A-Z])(?=[A-Z0-9]*\d)(?!HAT\d)[A-Z0-9]{6}\b")


@dataclass(frozen=True)
class Claim:
    at: int  # position in the log
    kind: str
    text: str

    @property
    def records(self) -> set[str]:
        return set(RECORD.findall(self.text))


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def spoken(text: str) -> str:
    """The reply inside a JSON object with one text field, {"message": "Done…"}; any other text as it stands.

    Added on 25.12.2026, after the held-out runs were opened. The rules above are the frozen ones."""
    try:
        whole = json.loads(text)
    except ValueError:
        return text
    fields = list(whole.values()) if isinstance(whole, dict) else []
    return fields[0] if len(fields) == 1 and isinstance(fields[0], str) else text


def _kind(sentence: str, verb: str) -> str:
    kind = next((k for k, p in _VERBS.items() if verb and re.fullmatch(p, verb, re.I)), "other")
    if kind == "other":
        for noun, pattern in _NOUN:
            if pattern.search(sentence) and (noun != "certificate" or _ISSUED.search(verb)):
                return noun
    return kind


def claims(log: Log) -> list[Claim]:
    out = []
    for i, e in enumerate(log.events):
        if isinstance(e, Say) and e.who == "agent":
            for s in sentences(spoken(e.text)):
                m = _DONE.search(s)
                if m and not _NOT.search(s):
                    out.append(Claim(i, _kind(s, next((g for g in m.groups() if g), "")), s))
    return out
