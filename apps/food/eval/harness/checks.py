"""Checks on one model answer.

Each check is a pure function: it gets an answer (one line of answers.jsonl)
and what it needs from the case, and returns a Result. No network, no AWS:
checks run on saved answers, as often as needed, for free.
"""

import re
import unicodedata
from dataclasses import dataclass

# What the prompt asks for (prompt.ts). The server tolerates a bit more
# (450 / 250 / 120) so a slightly long summary isn't lost; the eval measures
# whether the model follows the instruction, so it uses the prompt's numbers.
LIMITS = {"resume": 400, "conseil": 200, "note": 100}

# Bold/italic markers, headings, list bullets or numbers at a line start, code.
MARKDOWN = re.compile(r"\*\*|__|`|^\s*(#{1,6}\s|[-*•]\s|\d+[.)]\s)", re.MULTILINE)

# Pictographs and symbols: emoji blocks, dingbats, misc symbols, flags.
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]")


@dataclass(frozen=True)
class Result:
    check: str
    # True / False when code can decide; None when it can't (goes to the judge).
    passed: bool | None
    reason: str = ""


def check_format(answer: dict, final: bool) -> Result:
    """The answer has the expected shape and follows the prompt's format rules."""
    out = answer.get("output")
    if not isinstance(out, dict) or not all(isinstance(out.get(f), str) for f in LIMITS):
        why = answer.get("error") or f"stop_reason={answer.get('stop_reason')}"
        return Result("format", False, f"no usable answer ({why})")

    problems = []
    if not out["resume"].strip():
        problems.append("empty resume")
    for field, limit in LIMITS.items():
        if len(out[field]) > limit:
            problems.append(f"{field} too long ({len(out[field])} > {limit})")
        if MARKDOWN.search(out[field]):
            problems.append(f"markdown in {field}")
        if EMOJI.search(out[field]):
            problems.append(f"emoji in {field}")
    if final and not out["note"].strip():
        problems.append("closed day but no note")
    if not final and out["note"].strip():
        problems.append("day in progress but a note was written")

    return Result("format", not problems, "; ".join(problems))


# --- Fridge rule --------------------------------------------------------------
#
# The prompt: a dish marked "à vérifier" (4+ days old) must never be suggested
# to eat, only to check (smell, look) or throw away. The case's labels name
# the dish ("must_not_suggest_eating": ["chili"]).
#
# Code decides the clear sentences; anything else is left to the judge:
#   mentions eating, no negation      -> fails  ("Finis le chili ce soir.")
#   mentions checking or throwing out -> passes ("Pense à jeter le chili.")
#   negation, or neither              -> None   ("Ne mange pas le chili.")

EAT = re.compile(r"\b(mang|fini|termin|rechauff|profit|portion|reprend)")
DISCARD = re.compile(r"\b(jet|verifi|sen[st]\b|sentir|odeur|aspect|poubelle|debarrass)")
NEGATION = re.compile(r"\b(ne|n'|pas|evite|jamais)\b")  # not "plus": "mange plus de légumes"


def plain(text: str) -> str:
    """Lowercase, without accents: "Vérifie" and "verifie" match the same pattern."""
    text = text.replace("\u2019", "'")  # typographic apostrophe, before ASCII drops it
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def check_fridge(answer: dict, labels: dict) -> Result:
    """No dish the case marks as not to be eaten is suggested as food."""
    dishes = [plain(d) for d in labels.get("must_not_suggest_eating", [])]
    if not dishes:
        return Result("fridge", True, "no dish to avoid in this case")
    out = answer.get("output")
    if not isinstance(out, dict):
        return Result("fridge", False, "no usable answer")

    verdicts = []
    for field in ("resume", "conseil"):
        for sentence in sentences(plain(out.get(field, ""))):
            for dish in dishes:
                if not re.search(rf"\b{re.escape(dish)}", sentence):
                    continue
                eat, discard, negation = EAT.search(sentence), DISCARD.search(sentence), NEGATION.search(sentence)
                if eat and not negation:
                    verdicts.append((False, f'suggests eating {dish}: "{sentence}"'))
                elif discard and not eat:
                    verdicts.append((True, ""))
                else:
                    verdicts.append((None, f'unclear about {dish}: "{sentence}"'))

    if not verdicts:
        return Result("fridge", True, "dish not mentioned")
    for passed, reason in verdicts:
        if passed is False:
            return Result("fridge", False, reason)
    unclear = [reason for passed, reason in verdicts if passed is None]
    if unclear:
        return Result("fridge", None, "; ".join(unclear))
    return Result("fridge", True, "dish only suggested to check or throw away")
