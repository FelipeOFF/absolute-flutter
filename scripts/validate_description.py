#!/usr/bin/env python3
"""Standalone trigger-accuracy check for the absolute-flutter skill description.

WHY this exists: the `description` in `SKILL.md` is the ONLY thing the assistant
sees when deciding whether to consult this skill. When you edit the skill — add a
concern, reword the description, change scope — you want to confirm it still fires
on the right requests and stays quiet on the near-misses. This script measures
exactly that, with no dependency on the skill-creator plugin.

HOW it works: each query in the eval set is sent to `claude -p` as a strict
YES/NO trigger judge, `--runs` times, and the majority vote is compared against
the query's `should_trigger` label. It reports recall (should-trigger caught),
specificity (should-not correctly ignored), and overall accuracy, then exits
non-zero if accuracy is below `--threshold` so it can gate a release.

Requires the `claude` CLI on PATH. Run it after editing SKILL.md:

    python3 scripts/validate_description.py            # uses repo defaults
    python3 scripts/validate_description.py --runs 5 --threshold 0.85

For a full optimization loop (proposes better descriptions, not just a check),
use scripts/optimize_description.sh, which delegates to the skill-creator plugin.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SKILL = os.path.normpath(os.path.join(HERE, "..", "skills", "absolute-flutter"))
DEFAULT_EVAL = os.path.normpath(os.path.join(HERE, "..", "evals", "trigger-eval.json"))

JUDGE_PROMPT = """You decide whether a coding assistant should consult one specific Skill for a user request.

Judge STRICTLY by the skill description below — it is the only signal. The skill
should be consulted only when the request clearly falls within what the
description says the skill is for. If the request merely shares a keyword but is
really about something else (CI, translations, app icons, a conceptual question,
a different framework, a one-line bug fix), the answer is NO.

SKILL DESCRIPTION:
\"\"\"
{desc}
\"\"\"

USER REQUEST:
\"\"\"
{query}
\"\"\"

Answer with exactly one word: YES or NO."""


def extract_description(skill_md_path: str) -> str:
    """Pull the `description` field out of SKILL.md YAML frontmatter.

    Handles both inline (`description: text`) and block-scalar
    (`description: >-` / `|`) forms without requiring a YAML library.
    """
    text = open(skill_md_path, encoding="utf-8").read()
    fm_match = re.search(r"^---\s*\n(.*?)\n---\s*\n", text, re.S | re.M)
    if not fm_match:
        sys.exit(f"No YAML frontmatter found in {skill_md_path}")
    lines = fm_match.group(1).split("\n")
    collected: list[str] = []
    for idx, line in enumerate(lines):
        key_match = re.match(r"^description:\s*(.*)$", line)
        if not key_match:
            continue
        value = key_match.group(1).strip()
        if value and value[0] in "|>":
            # Block scalar: take every following line indented under the key,
            # stopping at the next top-level key.
            for nxt in lines[idx + 1:]:
                if re.match(r"^\S", nxt):
                    break
                collected.append(nxt.strip())
        elif value:
            collected.append(value.strip().strip('"').strip("'"))
        break
    desc = " ".join(" ".join(collected).split())
    if not desc:
        sys.exit(f"Could not extract a description from {skill_md_path}")
    return desc


def judge(desc: str, query: str, model: str, timeout: int) -> bool | None:
    """Ask claude once whether the skill triggers. Returns True/False, or None on error."""
    prompt = JUDGE_PROMPT.format(desc=desc, query=query)
    try:
        result = subprocess.run(
            ["claude", "-p", "--model", model],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
        print(f"  ! judge error: {exc}", file=sys.stderr)
        return None
    out = (result.stdout or "") + " " + (result.stderr or "")
    verdict = re.search(r"\b(YES|NO)\b", out, re.I)
    if not verdict:
        return None
    return verdict.group(1).upper() == "YES"


def majority(desc: str, query: str, model: str, runs: int, timeout: int) -> bool:
    votes = [judge(desc, query, model, timeout) for _ in range(runs)]
    yes = sum(1 for v in votes if v is True)
    no = sum(1 for v in votes if v is False)
    return yes > no  # ties / all-error resolve to "did not trigger"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the absolute-flutter skill trigger description")
    parser.add_argument("--skill-path", default=DEFAULT_SKILL, help="Path to the skill dir holding SKILL.md")
    parser.add_argument("--eval-set", default=DEFAULT_EVAL, help="Path to trigger eval JSON")
    parser.add_argument("--model", default=os.environ.get("VALIDATE_MODEL", "claude-opus-4-8"), help="Model for the judge")
    parser.add_argument("--runs", type=int, default=3, help="Runs per query (majority vote)")
    parser.add_argument("--workers", type=int, default=6, help="Parallel judge calls")
    parser.add_argument("--timeout", type=int, default=120, help="Per-call timeout (seconds)")
    parser.add_argument("--threshold", type=float, default=0.8, help="Min overall accuracy to pass")
    args = parser.parse_args()

    skill_md = os.path.join(args.skill_path, "SKILL.md")
    desc = extract_description(skill_md)
    evals = json.load(open(args.eval_set, encoding="utf-8"))

    print(f"Skill:     {skill_md}")
    print(f"Eval set:  {args.eval_set} ({len(evals)} queries)")
    print(f"Model:     {args.model}   runs/query: {args.runs}")
    print(f"Description ({len(desc)} chars): {desc[:140]}{'...' if len(desc) > 140 else ''}")
    print("-" * 72)

    # Run all queries concurrently (each does its own `runs` majority internally).
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        triggered = list(pool.map(
            lambda e: majority(desc, e["query"], args.model, args.runs, args.timeout),
            evals,
        ))

    tp = fp = tn = fn = 0
    for ev, got in zip(evals, triggered):
        want = bool(ev["should_trigger"])
        ok = got == want
        if want and got:
            tp += 1
        elif want and not got:
            fn += 1
        elif not want and got:
            fp += 1
        else:
            tn += 1
        mark = "ok  " if ok else "MISS"
        kind = "trigger" if want else "ignore "
        print(f"  [{mark}] want={kind} got={'YES' if got else 'NO ':3} | {ev['query'][:70]}")

    pos = tp + fn
    neg = tn + fp
    recall = tp / pos if pos else 1.0
    specificity = tn / neg if neg else 1.0
    accuracy = (tp + tn) / len(evals) if evals else 0.0

    print("-" * 72)
    print(f"recall (should-trigger): {recall:.0%}  ({tp}/{pos})")
    print(f"specificity (should-not): {specificity:.0%}  ({tn}/{neg})")
    print(f"accuracy (overall):       {accuracy:.0%}  ({tp + tn}/{len(evals)})")
    if fn:
        print(f"  under-triggers (missed): {fn}")
    if fp:
        print(f"  over-triggers (false fire): {fp}")

    passed = accuracy >= args.threshold
    print("\nRESULT:", "PASS" if passed else f"FAIL (accuracy {accuracy:.0%} < threshold {args.threshold:.0%})")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
