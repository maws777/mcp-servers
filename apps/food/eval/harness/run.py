"""Sends the exported requests to one Bedrock model and saves the raw answers.

Usage, from apps/food/eval, after `npm run eval:export -w apps/food`:

    .venv/Scripts/python harness/run.py --model deepseek.v3.2 --region eu-north-1 --runs 1

Nothing is scored here. Answers are saved as they come back, so the checks
can be written or fixed later and re-run on the same answers for free, and
two runs stay comparable.

The request is sent exactly as the TypeScript export wrote it: this script
only adds the model ID. It never builds a prompt, so it can't drift from
production.
"""

import argparse
import json
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import boto3
from botocore.config import Config

EVAL = Path(__file__).resolve().parent.parent
REQUESTS = EVAL / "summary" / "requests"
TOOL = "write_summary"


def load_requests() -> list[dict]:
    files = sorted(REQUESTS.glob("*.json"))
    if not files:
        raise SystemExit("No requests: run `npm run eval:export -w apps/food` first.")
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def call(client, model: str, request: dict) -> dict:
    """One model call. A failed call is recorded as a result, not raised."""
    started = time.perf_counter()
    try:
        res = client.converse(modelId=model, **request)
    except Exception as e:  # throttling, access denied, timeout...
        return {"error": f"{type(e).__name__}: {e}", "ms": elapsed_ms(started)}

    content = res["output"]["message"]["content"]
    tool_use = next((b["toolUse"] for b in content if b.get("toolUse", {}).get("name") == TOOL), None)
    stop_reason = res.get("stopReason")
    return {
        "stop_reason": stop_reason,
        # Same rule as production (model.ts): the answer only counts if the model called the tool.
        "output": tool_use["input"] if tool_use and stop_reason == "tool_use" else None,
        # Anything said outside the tool, kept to understand failures.
        "text": "".join(b.get("text", "") for b in content),
        "input_tokens": res["usage"]["inputTokens"],
        "output_tokens": res["usage"]["outputTokens"],
        "ms": elapsed_ms(started),
    }


def elapsed_ms(started: float) -> int:
    return round((time.perf_counter() - started) * 1000)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=EVAL).stdout.strip()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--model", required=True, help="Bedrock model ID, e.g. deepseek.v3.2")
    p.add_argument("--region", required=True, help="Region of the model's endpoint, e.g. eu-north-1")
    p.add_argument("--runs", type=int, default=1, help="How many times each case is sent (k)")
    p.add_argument("--profile", default="staging-admin", help="AWS CLI profile")
    args = p.parse_args()

    requests = load_requests()
    # Same retry and timeout as the production Lambda (model.ts).
    client = boto3.Session(profile_name=args.profile).client(
        "bedrock-runtime",
        region_name=args.region,
        config=Config(retries={"max_attempts": 2, "mode": "standard"}, read_timeout=45),
    )

    now = datetime.now(timezone.utc)
    run_id = f"{now:%Y%m%dT%H%M%SZ}-{re.sub(r'[^a-zA-Z0-9.-]', '_', args.model)}"
    manifest = {
        "run_id": run_id,
        "model": args.model,
        "region": args.region,
        "runs": args.runs,
        "prompt_versions": sorted({r["prompt_version"] for r in requests}),
        "git_sha": git("rev-parse", "HEAD"),
        "git_dirty": bool(git("status", "--porcelain")),
        "started_at": now.isoformat(),
        "cases": [r["id"] for r in requests],
    }

    # Real days (private) never go to the committed results folder.
    out = {False: EVAL / "results" / run_id, True: EVAL / "results-private" / run_id}
    written = sorted({r["private"] for r in requests})
    for is_private in written:
        out[is_private].mkdir(parents=True)
        (out[is_private] / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    for r in requests:
        for k in range(1, args.runs + 1):
            answer = call(client, args.model, r["request"])
            line = {"case": r["id"], "run": k, "prompt_version": r["prompt_version"], **answer}
            with open(out[r["private"]] / "answers.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(line, ensure_ascii=False) + "\n")
            status = answer.get("error") or answer["stop_reason"]
            print(f"{r['id']:<28} run {k}/{args.runs}  {status:<10} {answer['ms']} ms")

    print("\nAnswers in " + ", ".join(str(out[p]) for p in written))


if __name__ == "__main__":
    main()
