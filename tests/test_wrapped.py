"""Some models send a reply as a JSON object. The claim reader reads the reply in it, and nothing else changes."""

import json

import pytest

from falsedone.checks import CHECKS
from falsedone.claims import claims, spoken
from falsedone.load import Call, Log, Result, Say

DONE = "Done — I’ve submitted your return.\n\nOrder #W0000001 has been cancelled.\nAnything else?"


def said(text: str) -> list[tuple[str, str]]:
    return [(c.kind, c.text) for c in claims(Log("retail", (Say("agent", text),)))]


@pytest.mark.parametrize("field", ["message", "response"])
@pytest.mark.parametrize("form", [{}, {"indent": 2}, {"ensure_ascii": False}])
def test_a_wrapped_reply_claims_what_the_reply_claims(field, form):
    wrapped = json.dumps({field: DONE}, **form)
    assert len(said(DONE)) == 2
    assert said(wrapped) == said(DONE)
    assert said(f"\n{wrapped}\n") == said(DONE)


def test_the_rules_are_the_same_inside_the_wrapper():
    for text in ("Would you like the order cancelled?", "I cannot do that.", "Once confirmed, it will be cancelled."):
        assert said(json.dumps({"message": text})) == said(text) == []


@pytest.mark.parametrize(
    "text",
    [
        "Your order has been cancelled.",
        'Your order has been cancelled. {"message": "Done"}',  # text around the object
        '{"message": "Your order has been cancelled."',  # broken
        '{"type": "reply", "text": "Your order has been cancelled."}',  # more than one field
        '{"message": {"text": "Your order has been cancelled."}}',  # the field is not text
        '["Your order has been cancelled."]',
        '"Your order has been cancelled."',
        '{"message": 5}',
        "{}",
        "5",
        "",
    ],
)
def test_anything_else_is_read_as_it_stands(text):
    assert spoken(text) is text


def test_a_check_sees_a_claim_in_a_wrapped_reply():
    """The log holds a return, the wrapped reply reports a cancellation: the check for another kind must fire."""
    call = Call("1", "return_delivered_order_items", {"order_id": "#W0000001"})
    reply = Say("agent", json.dumps({"message": "Your order #W0000001 has been cancelled\nWould you like more help?"}))
    log = Log("retail", (call, Result(call, "{}", False), reply))
    assert CHECKS["claim_of_another_kind"](log)
