#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
"""Run a synthetic respondent panel over concepts and summarize the ratings.

Each persona sees each concept in its own isolated `claude -p` call and answers in
free text; a separate rater call maps that text to a 5-point scale.

Usage:
    panel.py run --personas P.jsonl --concept ID=PATH[,PATH...] ... --question Q
                 --scale L1 L2 L3 L4 L5 --language LANG --out DIR
                 [--model M] [--effort LEVEL] [--jobs N] [--dry-run]
    panel.py report DIR
    panel.py answers DIR [--concept ID] [--split VALUE]

personas.jsonl rows: {"id": "...", "profile": "<who this person is, in LANG>"},
plus an optional "split" value that `report` breaks paired differences down by.
DIR/responses.jsonl rows: {"persona", "concept", ["split"], "answer",
"rating" | "error", "cost_usd", "usage", "models"}, where "usage" sums tokens
by billing class over both calls and "models" lists the model IDs that served
them; DIR/run.json holds the question, scale, language, model, and effort (when
given).
Concept paths ending in .png/.jpg/.jpeg/.gif/.webp are sent as images, others as
text. Rerunning `run` with the same --out skips pairs that already succeeded.
"""

import argparse
import base64
import json
import random
import statistics
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from operator import itemgetter
from pathlib import Path
from typing import Any
lazy from collections.abc import Sequence

IMAGE_TYPES = {
    ".gif": "image/gif",
    ".jpeg": "image/jpeg",
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}
SCALE_POINTS = 5
RATING_SCHEMA = {
    "type": "object",
    "properties": {
        "rating": {"type": "integer", "minimum": 1, "maximum": SCALE_POINTS}
    },
    "required": ["rating"],
}
BOOTSTRAP_ROUNDS = 2000
USAGE_KEYS = (
    "input_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
    "output_tokens",
)
EFFORT_LEVELS = ("low", "medium", "high", "xhigh", "max")


class CallError(RuntimeError):
    def __init__(self, role: str, problem: str) -> None:
        super().__init__(f"{role} call {problem}")


class EmptyAnswerError(RuntimeError):
    def __init__(self) -> None:
        super().__init__("persona call returned an empty answer")


@dataclass
class Spend:
    cost_usd: float = 0.0
    usage: dict[str, int] = field(default_factory=lambda: dict.fromkeys(USAGE_KEYS, 0))
    models: set[str] = field(default_factory=set)

    def add(self, result: dict[str, Any], role: str) -> None:
        self.cost_usd += float(result.get("total_cost_usd", 0.0))
        usage = result.get("usage") or {}
        for key in USAGE_KEYS:
            self.usage[key] += int(usage.get(key, 0))
        self.models.update(result.get("modelUsage") or {})
        if result.get("is_error"):
            raise RuntimeError(result.get("result") or f"{role} call failed")
        if result.get("stop_reason") == "refusal":
            raise CallError(role, "refused")


def isolated_claude(args: argparse.Namespace, system_prompt: str) -> list[str]:
    # The user's `language` setting overrides a language stated in --system-prompt
    # (observed in Claude Code 2.1.332), so user settings are excluded entirely.
    return [
        "claude",
        "-p",
        "--safe-mode",
        "--setting-sources",
        "",
        "--no-session-persistence",
        "--tools",
        "",
        "--model",
        args.model,
        *(["--effort", args.effort] if args.effort else []),
        "--system-prompt",
        system_prompt,
    ]


def load_concept(spec: str) -> tuple[str, list[dict[str, Any]]]:
    concept_id, _, paths = spec.partition("=")
    if not concept_id or not paths:
        sys.exit(f"--concept must be ID=PATH[,PATH...]: {spec}")
    blocks = []
    for raw in paths.split(","):
        path = Path(raw).expanduser()
        media_type = IMAGE_TYPES.get(path.suffix.lower())
        if media_type is not None:
            data = base64.b64encode(path.read_bytes()).decode()
            source = {"type": "base64", "media_type": media_type, "data": data}
            blocks.append({"type": "image", "source": source})
        else:
            blocks.append({"type": "text", "text": path.read_text()})
    return concept_id, blocks


def persona_prompt(profile: str, language: str) -> str:
    return (
        "You are the person described below, taking part in a survey. "
        "Stay in character.\n\n"
        f"{profile}\n\n"
        f"Reply in {language}, in 2 to 4 sentences, in your own voice. "
        "Do not give numbers, scores, ratings, or scale positions: "
        "say how you feel and why. Judge the offer exactly as shown, assuming "
        "nothing it does not state."
    )


def rater_prompt(question: str, scale: list[str]) -> str:
    points = "\n".join(f"{i}: {label}" for i, label in enumerate(scale, 1))
    return (
        "You rate free-text survey answers on a 5-point scale. Given a respondent's "
        "answer to the question below, choose the scale point that respondent would "
        "most likely have picked. Rate the decision as things stand: intent that "
        "depends on something the respondent wishes for (a free trial, a lower "
        "price) counts as that condition not being met.\n\n"
        f"Question: {question}\n\nScale:\n{points}"
    )


def elicit(
    args: argparse.Namespace,
    cwd: str,
    profile: str,
    blocks: list[dict[str, Any]],
    spend: Spend,
) -> str:
    content = [*blocks, {"type": "text", "text": args.question}]
    message = {"type": "user", "message": {"role": "user", "content": content}}
    command = [
        *isolated_claude(args, persona_prompt(profile, args.language)),
        "--input-format",
        "stream-json",
        "--output-format",
        "stream-json",
        "--verbose",
    ]
    proc = subprocess.run(  # noqa: S603
        command,
        input=json.dumps(message) + "\n",
        capture_output=True,
        text=True,
        cwd=cwd,
        check=False,
    )
    for line in reversed(proc.stdout.splitlines()):
        event = json.loads(line)
        if event.get("type") == "result":
            spend.add(event, "persona")
            answer: object = event["result"]
            if not isinstance(answer, str):
                raise RuntimeError(type(answer).__name__)
            if not answer.strip():
                raise EmptyAnswerError
            return answer.strip()
    raise RuntimeError(proc.stderr.strip() or "persona call returned no result")


def rate(args: argparse.Namespace, cwd: str, answer: str, spend: Spend) -> int:
    command = [
        *isolated_claude(args, rater_prompt(args.question, args.scale)),
        "--output-format",
        "json",
        "--json-schema",
        json.dumps(RATING_SCHEMA),
        f"Respondent's answer:\n{answer}",
    ]
    proc = subprocess.run(  # noqa: S603
        command, capture_output=True, text=True, cwd=cwd, check=False
    )
    try:
        result = json.loads(proc.stdout)
    except json.JSONDecodeError as error:
        message = proc.stderr.strip() or "rater call returned no JSON"
        raise RuntimeError(message) from error
    spend.add(result, "rater")
    if "structured_output" not in result:
        raise RuntimeError(result.get("result") or "rater call failed")
    return int(result["structured_output"]["rating"])


def run(args: argparse.Namespace) -> None:
    personas = [
        json.loads(line)
        for line in Path(args.personas).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    concepts = dict(load_concept(spec) for spec in args.concept)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    responses = out / "responses.jsonl"
    done = set()
    if responses.exists():
        for line in responses.read_text().splitlines():
            row = json.loads(line)
            if "rating" in row:
                done.add((row["persona"], row["concept"]))
    pairs = [
        (persona, concept_id)
        for persona in personas
        for concept_id in concepts
        if (persona["id"], concept_id) not in done
    ]
    print(
        f"{len(personas)} personas x {len(concepts)} concepts: "
        f"{len(pairs)} pairs to run ({len(done)} already done), "
        f"{2 * len(pairs)} claude calls on {args.model}",
        file=sys.stderr,
    )
    meta = {
        "question": args.question,
        "scale": args.scale,
        "language": args.language,
        "model": args.model,
    }
    if args.effort:
        meta["effort"] = args.effort
    run_file = out / "run.json"
    if run_file.exists() and json.loads(run_file.read_text()) != meta:
        sys.exit(
            f"{run_file} has a different question, scale, language, model, or effort"
        )
    if args.dry_run or not pairs:
        return
    run_file.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    lock = threading.Lock()
    cost = 0.0
    counts = {"ok": 0, "failed": 0}

    def work(pair: tuple[dict[str, Any], str]) -> None:
        nonlocal cost
        persona, concept_id = pair
        row: dict[str, object] = {"persona": persona["id"], "concept": concept_id}
        if "split" in persona:
            row["split"] = persona["split"]
        spend = Spend()
        with tempfile.TemporaryDirectory() as cwd:
            try:
                answer = elicit(
                    args, cwd, persona["profile"], concepts[concept_id], spend
                )
                row["answer"] = answer
                row["rating"] = rate(args, cwd, answer, spend)
            except (RuntimeError, json.JSONDecodeError, KeyError) as error:
                row["error"] = str(error)
        row["cost_usd"] = spend.cost_usd
        row["usage"] = spend.usage
        row["models"] = sorted(spend.models)
        with lock:
            with responses.open("a") as file:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
            cost += spend.cost_usd
            counts["ok" if "rating" in row else "failed"] += 1
            print(
                f"\r{counts['ok']} ok, {counts['failed']} failed, ${cost:.2f}",
                end="",
                file=sys.stderr,
            )

    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(work, pairs))
    print(file=sys.stderr)


def bootstrap_means(values: Sequence[float], rng: random.Random) -> list[float]:
    return sorted(
        statistics.fmean(rng.choices(values, k=len(values)))
        for _ in range(BOOTSTRAP_ROUNDS)
    )


def interval(means: list[float]) -> str:
    low = means[int(0.025 * BOOTSTRAP_ROUNDS)]
    high = means[int(0.975 * BOOTSTRAP_ROUNDS) - 1]
    return f"{low:.2f} to {high:.2f}"


def print_header(meta: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    served = sorted({model for row in rows for model in row.get("models", [])})
    model = meta["model"] + (f" ({', '.join(served)})" if served else "")
    if "effort" in meta:
        model += f", effort {meta['effort']}"
    print(f"Question: {meta['question']}")
    print(f"Model: {model} (synthetic panel, not human data)")
    if len(served) > 1:
        print("Warning: answers came from more than one model; rerun into a new DIR")
    spent = sum(row.get("cost_usd", 0.0) for row in rows)
    tokens = {
        key: sum(row.get("usage", {}).get(key, 0) for row in rows) for key in USAGE_KEYS
    }
    print(
        f"Cost: ${spent:.2f} over {len(rows)} attempts "
        f"(${spent / len(rows):.4f} per attempt); tokens: "
        + ", ".join(f"{key} {value}" for key, value in tokens.items())
        + "\n"
    )


def report(args: argparse.Namespace) -> None:
    out = Path(args.dir)
    meta = json.loads((out / "run.json").read_text())
    lines = (out / "responses.jsonl").read_text().splitlines()
    rows = [json.loads(line) for line in lines]
    ratings: dict[str, dict[str, int]] = {row["concept"]: {} for row in rows}
    for row in rows:
        if "rating" in row:
            ratings[row["concept"]][row["persona"]] = row["rating"]
    failed: dict[str, int] = {}
    for persona, concept in {
        (r["persona"], r["concept"]) for r in rows if "error" in r
    }:
        if persona not in ratings.get(concept, {}):
            failed[concept] = failed.get(concept, 0) + 1
    rng = random.Random(0)  # noqa: S311
    print_header(meta, rows)
    points = range(1, SCALE_POINTS + 1)
    print(
        "| concept | n | failed | mean | 95% CI | "
        + " | ".join(map(str, points))
        + " |"
    )
    print("|---|---|---|---|---|" + "---|" * SCALE_POINTS)
    for concept in [c for c in ratings if not ratings[c]]:
        print(f"| {concept} | 0 | {failed.get(concept, 0)} | | | {'| ' * SCALE_POINTS}")
    ranked = sorted(
        [c for c in ratings if ratings[c]],
        key=lambda c: statistics.fmean(ratings[c].values()),
        reverse=True,
    )
    for concept in ranked:
        values = list(ratings[concept].values())
        spread = " | ".join(str(values.count(i)) for i in points)
        print(
            f"| {concept} | {len(values)} | {failed.get(concept, 0)} "
            f"| {statistics.fmean(values):.2f} "
            f"| {interval(bootstrap_means(values, rng))} | {spread} |"
        )
    if len(ranked) > 1:
        print_paired(ratings, ranked, rng, "all personas")
        splits = {row["persona"]: row["split"] for row in rows if "split" in row}
        for value in sorted(set(splits.values())):
            subset = {
                c: {p: r for p, r in ratings[c].items() if splits.get(p) == value}
                for c in ranked
            }
            print_paired(
                subset,
                sorted(
                    [c for c in ranked if subset[c]],
                    key=lambda c: statistics.fmean(subset[c].values()),
                    reverse=True,
                ),
                rng,
                f"split {value}",
            )


def print_paired(
    ratings: dict[str, dict[str, int]],
    ranked: list[str],
    rng: random.Random,
    group: str,
) -> None:
    means = ", ".join(
        f"{c} {statistics.fmean(ratings[c].values()):.2f}" for c in ranked
    )
    print(f"\nPaired differences, {group} (means: {means}):\n")
    print("| higher | lower | n | mean diff | 95% CI | share of resamples > 0 |")
    print("|---|---|---|---|---|---|")
    for i, a in enumerate(ranked):
        for b in ranked[i + 1 :]:
            shared = sorted(ratings[a].keys() & ratings[b].keys())
            if not shared:
                continue
            diffs = [ratings[a][p] - ratings[b][p] for p in shared]
            resampled = bootstrap_means(diffs, rng)
            share = sum(m > 0 for m in resampled) / BOOTSTRAP_ROUNDS
            print(
                f"| {a} | {b} | {len(shared)} | {statistics.fmean(diffs):.2f} "
                f"| {interval(resampled)} | {share:.0%} |"
            )


def answers(args: argparse.Namespace) -> None:
    lines = (Path(args.dir) / "responses.jsonl").read_text().splitlines()
    rows = [
        row
        for row in map(json.loads, lines)
        if "rating" in row
        and args.concept in {None, row["concept"]}
        and args.split in {None, row.get("split")}
    ]
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        groups.setdefault((row["concept"], row.get("split", "")), []).append(row)
    for (concept, split), group in sorted(groups.items()):
        print(f"## {concept}" + (f", split {split}" if split else "") + "\n")
        for row in sorted(group, key=itemgetter("rating", "persona")):
            print(f"- {row['persona']} ({row['rating']}): {row['answer']}")
        print()


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    run_parser = commands.add_parser("run", help="collect answers and ratings")
    run_parser.add_argument("--personas", required=True)
    run_parser.add_argument(
        "--concept", action="append", required=True, metavar="ID=PATH[,PATH...]"
    )
    run_parser.add_argument("--question", required=True)
    run_parser.add_argument(
        "--scale", nargs=SCALE_POINTS, required=True, metavar="LABEL"
    )
    run_parser.add_argument("--language", required=True)
    run_parser.add_argument("--out", required=True)
    run_parser.add_argument(
        "--model",
        default="sonnet",
        help="claude model alias or ID (default: %(default)s)",
    )
    run_parser.add_argument(
        "--effort",
        choices=EFFORT_LEVELS,
        help="passed to claude --effort (default: the CLI's own default)",
    )
    run_parser.add_argument("--jobs", type=int, default=8)
    run_parser.add_argument("--dry-run", action="store_true")
    run_parser.set_defaults(func=run)
    report_parser = commands.add_parser("report", help="summarize a finished run")
    report_parser.add_argument("dir")
    report_parser.set_defaults(func=report)
    answers_parser = commands.add_parser(
        "answers", help="print rated answers grouped by concept and split"
    )
    answers_parser.add_argument("dir")
    answers_parser.add_argument("--concept")
    answers_parser.add_argument("--split")
    answers_parser.set_defaults(func=answers)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
