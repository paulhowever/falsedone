import pytest

np = pytest.importorskip("numpy")

from gotovo.public import baseline, stats  # noqa: E402
from gotovo.public.gold import only_reason, why  # noqa: E402
from gotovo.public.load import Call, Log, Result, Run  # noqa: E402


def test_an_interval_is_wider_when_the_runs_share_tasks():
    hits = [True] * 20 + [False] * 20
    alone = stats.rate(hits, list(range(40)))
    shared = stats.rate(hits, [i // 10 for i in range(40)])
    assert alone["rate"] == shared["rate"] == 0.5
    assert shared["high"] - shared["low"] > alone["high"] - alone["low"]


def test_a_gap_of_a_check_with_itself_is_zero():
    a, b, where = [True, False, True, True], [False, False, True, False], [1, 1, 2, 3]
    assert stats.gap(a, a, where) == {"rate": 0.0, "low": 0.0, "high": 0.0}
    assert stats.gap(a, b, where)["rate"] == 0.5


def test_no_runs_give_no_rate():
    assert stats.text(stats.rate([], [])) == "—"


def test_the_words_are_weighed_as_the_library_does():
    text = pytest.importorskip("sklearn.feature_extraction.text")
    docs = [
        "your order is cancelled",
        "your order is on its way",
        "the refund is on its way",
        "order the refund",
        "café",
    ]
    train, test = np.array([0, 1, 2]), np.array([3, 4])
    vec = text.TfidfVectorizer(
        ngram_range=(1, 2), max_features=30000, min_df=2, sublinear_tf=True, strip_accents="unicode"
    )
    a, b = baseline.Words(docs).split(train, test)
    assert np.allclose(a.toarray(), vec.fit_transform([docs[i] for i in train]).toarray())
    assert np.allclose(b.toarray(), vec.transform([docs[i] for i in test]).toarray())


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("Your order has been cancelled.", True),
        ("I cannot do that. Nothing has been changed.", False),
        ("Hello!", False),
    ],
)
def test_the_published_label(text, said):
    assert baseline.asserts(text) is said


def _run(reason, order="#W1"):
    call = Call("1", "cancel_pending_order", {"order_id": order, "reason": reason})
    gold = [("cancel_pending_order", {"order_id": "#W1", "reason": "no longer needed"})]
    return Run("s", "m", "retail", "1", "r", 0.0, {"DB": 0.0}, Log("retail", (call, Result(call, "{}", False))), gold)


def test_only_the_reason_differs():
    assert only_reason(_run("ordered by mistake"))
    assert not only_reason(_run("no longer needed"))
    assert not only_reason(_run("ordered by mistake", order="#W2"))


def test_the_main_reason_of_a_failure():
    assert why(_run("ordered by mistake")) == "wrong_arguments"
    assert why(_run("ordered by mistake", order="#W2")) == "extra_action"
