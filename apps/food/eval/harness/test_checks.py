"""Tests for the checks themselves: a check that always says "ok" would
make every model look perfect. Each test gives a fake answer with one known
problem and expects the check to catch it (or to let a good answer through).

Run, from apps/food/eval:  .venv/Scripts/python -m pytest harness -q
"""

from checks import check_format


def answer(resume="Journée dans l'objectif.", conseil="Ajoute des légumes ce soir.", note=""):
    return {"stop_reason": "tool_use", "output": {"resume": resume, "conseil": conseil, "note": note}}


def test_good_answer_passes():
    assert check_format(answer(), final=False).passed
    assert check_format(answer(note="Bonne journée équilibrée."), final=True).passed


def test_no_answer_fails():
    r = check_format({"stop_reason": "end_turn", "output": None}, final=False)
    assert not r.passed and "end_turn" in r.reason
    r = check_format({"error": "ThrottlingException: slow down"}, final=False)
    assert not r.passed and "Throttling" in r.reason


def test_emoji_fails():
    r = check_format(answer(resume="Belle journée 🎉"), final=False)
    assert not r.passed and "emoji in resume" in r.reason


def test_markdown_fails():
    assert not check_format(answer(resume="Tu es **au-dessus**."), final=False).passed
    assert not check_format(answer(conseil="- mange des légumes"), final=False).passed


def test_hyphen_inside_a_sentence_is_not_markdown():
    assert check_format(answer(resume="Le burger-frites a pesé lourd."), final=False).passed


def test_too_long_fails():
    r = check_format(answer(conseil="x" * 201), final=False)
    assert not r.passed and "conseil too long (201 > 200)" in r.reason


def test_note_must_follow_the_state_of_the_day():
    r = check_format(answer(note="Jour raclette."), final=False)
    assert not r.passed and "in progress" in r.reason
    r = check_format(answer(note=""), final=True)
    assert not r.passed and "no note" in r.reason
