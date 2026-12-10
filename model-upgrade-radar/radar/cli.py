"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from radar.adapters import BotError, make_adapter
from radar.appio import App, load_app, save_results
from radar.clients import Budget, BudgetExceeded, make_client
from radar.evalsuite import affected_ids, load_seeds, render_suite_markdown, run_seed_suite
from radar.geninputs import generate_inputs
from radar.htmlreport import render_html
from radar.pipeline import Comparison, compare_bot, compare_versions
from radar.report import decide, render_markdown, summarize

DEFAULT_JUDGE = "claude-haiku-5-5"
DEFAULT_MAX_CALLS = 2000


def _common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("app", type=Path, help="path to an example app folder")
    parser.add_argument("--old", required=True, help="model name for the old version")
    parser.add_argument("--new", required=True, help="model name for the new version")
    parser.add_argument(
        "--bot",
        help="test a real bot instead of calling the model directly: 'python:module:function' "
        "or an http(s) URL (--old/--new are then the models the BOT should use)",
    )
    parser.add_argument(
        "--allow-remote",
        action="store_true",
        help="allow --bot to be a non-local HTTP host (test inputs leave this machine)",
    )
    parser.add_argument("--judge", default=DEFAULT_JUDGE, help="model that judges and explains")
    parser.add_argument("--cache-dir", type=Path, default=Path(".radar_cache"))
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument(
        "--max-calls",
        type=int,
        default=DEFAULT_MAX_CALLS,
        help="abort if more than this many real API calls are needed (cache hits are free)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="radar", description="Model Upgrade Radar")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="compare two model/prompt versions on an example app")
    _common(run)
    run.add_argument("--new-prompt", type=Path, help="prompt file to use for the new version")
    run.add_argument("--verify", action="store_true", help="verify each hypothesis on new inputs")
    run.add_argument("--out", type=Path, default=Path("runs"))

    ev = sub.add_parser("eval", help="measure detection on the app's seeded regressions")
    _common(ev)
    ev.add_argument(
        "--record",
        type=Path,
        nargs="?",
        const=Path(".doc/RESULTS.md"),
        help="append the measured results to this file (default .doc/RESULTS.md)",
    )

    gen = sub.add_parser("gen-inputs", help="generate a varied inputs.jsonl for an example app")
    gen.add_argument("app", type=Path, help="path to an example app folder")
    gen.add_argument("--n", type=int, default=300, help="number of inputs to generate")
    gen.add_argument("--model", default=DEFAULT_JUDGE, help="model that writes the inputs")
    gen.add_argument("--out", type=Path, help="output file (default: <app>/inputs.jsonl)")
    gen.add_argument("--force", action="store_true", help="overwrite an existing output file")
    gen.add_argument("--cache-dir", type=Path, default=Path(".radar_cache"))
    gen.add_argument("--max-calls", type=int, default=200)
    return parser


def _comparer(args: argparse.Namespace, app: App):
    """Return (judge client, compare(new_prompt, verify) -> Comparison) for model or bot mode."""
    budget = Budget(args.max_calls)
    judge = make_client(args.judge, args.cache_dir, budget)
    if args.bot:
        old_bot = make_adapter(args.bot, args.cache_dir, budget, allow_remote=args.allow_remote)
        new_bot = make_adapter(
            args.bot, args.cache_dir, budget, namespace="new", allow_remote=args.allow_remote
        )

        def compare(new_prompt: str | None, verify: bool = False) -> Comparison:
            if verify:
                raise BotError("--verify is not supported together with --bot yet")
            return compare_bot(
                app, old_bot, new_bot, args.old, args.new, judge, new_prompt, args.workers
            )

        return judge, compare

    old = make_client(args.old, args.cache_dir, budget)
    new = make_client(args.new, args.cache_dir, budget, namespace="new")

    def compare_models(new_prompt: str | None, verify: bool = False) -> Comparison:
        return compare_versions(
            app, old, new, judge, new_prompt=new_prompt, workers=args.workers, verify=verify
        )

    return judge, compare_models


def cmd_run(args: argparse.Namespace) -> int:
    app = load_app(args.app)
    new_prompt = args.new_prompt.read_text(encoding="utf-8").strip() if args.new_prompt else None
    _, compare = _comparer(args, app)
    comparison = compare(new_prompt, args.verify)
    out_dir = args.out / f"{app.name}-{datetime.now():%Y%m%d-%H%M%S}"
    out_dir.mkdir(parents=True)
    save_results(out_dir / "old.jsonl", comparison.old_results)
    save_results(out_dir / "new.jsonl", comparison.new_results)
    report = render_markdown(
        app.name,
        comparison.old_name,
        comparison.new_name,
        comparison.differences,
        len(app.inputs),
        comparison.clusters,
        comparison.verifications,
    )
    (out_dir / "report.md").write_text(report, encoding="utf-8")
    html_report = render_html(
        app.name,
        comparison.old_name,
        comparison.new_name,
        comparison.differences,
        len(app.inputs),
        comparison.clusters,
        comparison.verifications,
    )
    (out_dir / "report.html").write_text(html_report, encoding="utf-8")
    print(summarize(comparison.differences, len(app.inputs)))
    decision = decide(comparison.clusters)
    print(f"Decision: {decision}")
    print(f"Report: {out_dir / 'report.md'}")
    print(f"HTML report (open in a browser): {out_dir / 'report.html'}")
    return 1 if decision == "no-go" else 0


def cmd_eval(args: argparse.Namespace) -> int:
    app = load_app(args.app)
    seeds = load_seeds(args.app)
    if not seeds:
        print(f"No seeds found in {args.app / 'seeds'}", file=sys.stderr)
        return 2
    judge_client, compare = _comparer(args, app)
    suite = run_seed_suite(
        app, seeds, None, None, judge_client, args.workers, compare=lambda prompt: compare(prompt)
    )
    suffix = f" via bot {args.bot}" if args.bot else ""
    text = render_suite_markdown(
        app.name, len(app.inputs), args.old + suffix, args.new + suffix, args.judge, suite
    )
    print(text)
    if args.record:
        args.record.parent.mkdir(parents=True, exist_ok=True)
        with args.record.open("a", encoding="utf-8") as f:
            f.write("\n" + text)
        print(f"Recorded to {args.record}")
    return 0


def cmd_gen_inputs(args: argparse.Namespace) -> int:
    app = load_app(args.app, require_inputs=False)
    out = args.out or args.app / "inputs.jsonl"
    if out.exists() and not args.force:
        print(f"{out} already exists. Use --force to overwrite it.", file=sys.stderr)
        return 2
    client = make_client(args.model, args.cache_dir, Budget(args.max_calls))
    inputs = generate_inputs(client, app.prompt, args.n, app.scenarios)
    lines = [json.dumps(item, ensure_ascii=False) for item in inputs]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(inputs)} inputs to {out}")
    floor = min(20, max(1, args.n // 10))
    for seed in load_seeds(args.app):
        if seed.is_control:
            continue
        matched = len(affected_ids(seed, inputs))
        flag = "" if matched >= floor else f"  WARNING: fewer than {floor}, add keywords or rerun"
        print(f"seed {seed.id}: matches {matched} inputs{flag}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        handlers = {"run": cmd_run, "eval": cmd_eval, "gen-inputs": cmd_gen_inputs}
        return handlers[args.command](args)
    except BudgetExceeded as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 3
    except BotError as exc:
        print(f"Bot error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
