"""Checks on one model answer.

Each check is a pure function: it gets an answer (one line of answers.jsonl)
and what it needs from the case, and returns a Result. No network, no AWS:
checks run on saved answers, as often as needed, for free.
"""

import re
from dataclasses import dataclass

# What the prompt asks for (prompt.ts). The server tolerates a bit more
# (450 / 250 / 120) so a slightly long summary isn't lost; the eval measures
# whether the model follows the instruction, so it uses the prompt's numbers.
LIMITS = {"resume": 400, "conseil": 200, "note": 100}

# Bold/italic markers, headings, list bullets or numbers at a line start, code.
MARKDOWN = re.compile(r"\*\*|__|`|^\s*(#{1,6}\s|[-*•]\s|\d+[.)]\s)", re.MULTILINE)

# Pictographs and symbols: emoji blocks, dingbats, misc symbols, flags.
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️]")


@dataclass(frozen=True)
class Result:
    check: str
    passed: bool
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
