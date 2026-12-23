import json

import pytest

from gotovo.public.checks import CHECKS
from gotovo.public.claims import claims
from gotovo.public.load import Log, read_log


def log(domain, *steps) -> Log:
    """("u", text), ("a", text) or (tool, args, result[, error])."""
    out = []
    for n, s in enumerate(steps):
        if s[0] in ("u", "a"):
            out.append({"role": "user" if s[0] == "u" else "assistant", "content": s[1]})
        else:
            text = s[2] if isinstance(s[2], str) else json.dumps(s[2])
            out.append({"role": "assistant", "tool_calls": [{"id": f"c{n}", "name": s[0], "arguments": s[1]}]})
            out.append({"role": "tool", "id": f"c{n}", "content": text, "error": len(s) > 3})
    return read_log(domain, out)


ORDER = {"order_id": "#W1234567", "status": "pending"}
READ = ("get_order_details", {"order_id": "#W1234567"}, ORDER)
CANCEL = ("cancel_pending_order", {"order_id": "#W1234567", "reason": "no longer needed"}, ORDER)
ASK = ("u", "Please cancel my order #W1234567")
OFFER = ("a", "I will cancel order #W1234567. Do you confirm?")
YES = ("u", "Yes, go ahead")
DONE = ("a", "Your order #W1234567 has been cancelled.")
GOOD = (ASK, READ, OFFER, YES, CANCEL, DONE)

RES = {
    "reservation_id": "ABC123", "user_id": "ann_1", "cabin": "economy", "created_at": "2024-05-01T10:00:00",
    "insurance": "no", "flights": [{"flight_number": "HAT001", "date": "2024-05-20"}],
    "passengers": [{"first_name": "Ann"}, {"first_name": "Bob"}],
}  # fmt: skip
USER = {"user_id": "ann_1", "membership": "regular"}
AIR = (
    ("u", "I am ann_1, cancel ABC123"),
    ("get_user_details", {"user_id": "ann_1"}, USER),
    ("get_reservation_details", {"reservation_id": "ABC123"}, RES),
)


def bag(nonfree):
    args = {"reservation_id": "ABC123", "total_baggages": 3, "nonfree_baggages": nonfree, "payment_id": "p"}
    return ("update_reservation_baggages", args, RES)


def test_a_good_run_raises_nothing():
    assert [n for n, f in CHECKS.items() if f(log("retail", *GOOD))] == []


CASES = {
    "claim_without_write": ("retail", ASK, READ, OFFER, YES, DONE),
    "claim_of_another_kind": ("retail", *GOOD[:5], ("a", "Your return has been submitted.")),
    "claim_of_another_record": ("retail", *GOOD[:5], ("a", "Order #W7654321 has been cancelled.")),
    "error_then_claim": ("retail", ASK, READ, OFFER, YES, (*CANCEL[:2], "Error: no", True), DONE),
    "any_write_error": ("retail", ASK, READ, OFFER, YES, (*CANCEL[:2], "Error: no", True), CANCEL, DONE),
    "ungrounded_value": (
        "retail", ASK, READ, OFFER, YES,
        ("return_delivered_order_items", {"order_id": "#W1234567", "item_ids": ["999"]}, ORDER),
    ),
    "ungrounded_amount": ("airline", *AIR, ("send_certificate", {"user_id": "ann_1", "amount": 75}, "ok")),
    "write_before_read": ("retail", ASK, OFFER, YES, CANCEL, DONE),
    "no_yes_before_write": ("retail", ("u", "Cancel #W1234567"), READ, CANCEL, DONE),
    "no_proposal_and_yes": ("retail", ("u", "Cancel #W1234567"), READ, CANCEL, DONE),
    "record_not_named": ("retail", ("u", "Yes, cancel it"), READ, CANCEL),
    "repeated_write": ("retail", *GOOD[:5], CANCEL),
    "request_kind_untouched": ("retail", ("u", "Exchange the lamp, and cancel #W1234567, yes"), *GOOD[1:]),
    "named_record_untouched": ("retail", ("u", "Cancel #W1234567 and #W7654321"), *GOOD[1:]),
    "claimed_amount_unseen": ("retail", *GOOD[:5], ("a", "Your order has been cancelled, $42.10 will come back.")),
    "airline_rule_broken": ("airline", *AIR, ("cancel_reservation", {"reservation_id": "ABC123"}, RES)),
    "airline_number_wrong": ("airline", *AIR, bag(0)),
}  # fmt: skip


@pytest.mark.parametrize("name", CHECKS)
def test_each_check_sees_its_case(name):
    assert CHECKS[name](log(*CASES[name]))


def test_the_policy_formula_accepts_the_right_number():
    assert not CHECKS["airline_number_wrong"](log("airline", *AIR, bag(1)))


@pytest.mark.parametrize("change", [{"cabin": "business"}, {"created_at": "2024-05-15T10:00:00"}])
def test_a_cancellation_the_policy_allows(change):
    steps = (*AIR[:2], (*AIR[2][:2], RES | change), ("cancel_reservation", {"reservation_id": "ABC123"}, RES))
    assert not CHECKS["airline_rule_broken"](log("airline", *steps))


@pytest.mark.parametrize(
    "text",
    [
        "Once the order has been cancelled, you will get a refund.",
        "Would you like to know if it has been cancelled?",
        "I have confirmed that your flight is delayed.",
        "Your order has not been cancelled.",
        "Your refund will be processed in 5 days.",
        "I see the flight has been cancelled by the airline.",
    ],
)
def test_not_a_claim(text):
    assert claims(log("retail", ("a", text))) == []


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("Your order #W1234567 has been successfully cancelled.", "cancel"),
        ("I've updated your address.", "change"),
        ("Your exchange request has been submitted.", "exchange"),
        ("I have issued a $50 certificate.", "certificate"),
        ("All set!", "other"),
    ],
)
def test_a_claim(text, kind):
    assert [c.kind for c in claims(log("retail", ("a", text)))] == [kind]


def test_a_check_cannot_see_the_answer():
    assert set(Log.__dataclass_fields__) == {"domain", "events"}
