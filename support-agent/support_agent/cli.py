"""Command line: build the knowledge base, chat once, or serve the HTTP API."""

from __future__ import annotations

import argparse
import os
import sys
import webbrowser
from pathlib import Path

from support_agent.agent import run_agent
from support_agent.config import KB_SOURCE_DIR, default_kb_db, default_model
from support_agent.demo import DemoLLM
from support_agent.kb import KnowledgeBase, load_chunks, make_embedder
from support_agent.llm import AnthropicLLM, Budget, BudgetedLLM, BudgetExceeded
from support_agent.prompt import SYSTEM_PROMPT
from support_agent.server import make_server

DEFAULT_MAX_CALLS = 500


def _kb_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--kb-db", type=Path, default=default_kb_db(), help="vector database folder"
    )
    parser.add_argument(
        "--embedder",
        choices=["minilm", "hashing"],
        default="minilm",
        help="minilm: real semantic search (downloads a ~80 MB model on first use); "
        "hashing: offline, word-match only, for tests and key-less development",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="support-agent")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest", help="split the knowledge base into chunks and index them")
    ingest.add_argument("--kb", type=Path, default=KB_SOURCE_DIR, help="markdown folder")
    _kb_args(ingest)

    sub.add_parser("prompt", help="print the default system prompt")

    chunks = sub.add_parser("chunks", help="show how the knowledge base is split into chunks")
    chunks.add_argument("--kb", type=Path, default=KB_SOURCE_DIR, help="markdown folder")
    chunks.add_argument("--full", action="store_true", help="print the full text of every chunk")

    for name in ("chat", "serve", "ui"):
        p = sub.add_parser(name)
        p.add_argument("--model", default=default_model())
        _kb_args(p)
        p.add_argument(
            "--max-calls",
            type=int,
            default=DEFAULT_MAX_CALLS,
            help="hard cap on real LLM calls for this process",
        )
    sub.choices["chat"].add_argument("message")
    ui = sub.choices["ui"]
    ui.add_argument("--port", type=int, default=8000)
    ui.add_argument("--demo", action="store_true", help="no AI model: show the UI and retrieval")
    ui.add_argument("--no-browser", action="store_true", help="do not open the browser")
    serve = sub.choices["serve"]
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument(
        "--allow-prompt-override",
        action="store_true",
        help="let callers send their own system_prompt (needed by Radar prompt tests; local only)",
    )
    return parser


def _open_kb(args: argparse.Namespace) -> KnowledgeBase | None:
    kb = KnowledgeBase(args.kb_db, make_embedder(args.embedder))
    if kb.count() == 0:
        print("The knowledge base is empty. Run: support-agent ingest", file=sys.stderr)
        return None
    return kb


def cmd_ingest(args: argparse.Namespace) -> int:
    chunks = load_chunks(args.kb)
    if not chunks:
        print(f"No markdown files found in {args.kb}", file=sys.stderr)
        return 2
    kb = KnowledgeBase(args.kb_db, make_embedder(args.embedder))
    kb.ingest(chunks)
    docs = len({c.doc_id for c in chunks})
    print(f"Indexed {len(chunks)} chunks from {docs} documents into {args.kb_db}")
    return 0


def cmd_chunks(args: argparse.Namespace) -> int:
    chunks = load_chunks(args.kb)
    if not chunks:
        print(f"No markdown files found in {args.kb}", file=sys.stderr)
        return 2
    for c in chunks:
        path = f"{c.title} > {c.section}" if c.section else c.title
        if args.full:
            print(f"--- {c.id} ({len(c.body)} chars) {path}\n{c.body}\n")
        else:
            preview = " ".join(c.body.split())[:60]
            print(f"{c.id:36} {len(c.body):4} chars  {path[:48]:48}  {preview}")
    sizes = [len(c.body) for c in chunks]
    docs = len({c.doc_id for c in chunks})
    print(
        f"\n{len(chunks)} chunks from {docs} documents; "
        f"size min/avg/max = {min(sizes)}/{sum(sizes) // len(sizes)}/{max(sizes)} characters"
    )
    return 0


def cmd_ui(args: argparse.Namespace, kb: KnowledgeBase) -> int:
    if args.demo:
        llm = DemoLLM()
    else:
        llm = BudgetedLLM(AnthropicLLM(), Budget(args.max_calls))
        if not os.environ.get("ANTHROPIC_API_KEY"):
            print("Note: ANTHROPIC_API_KEY is not set; answers will fail unless you are signed in.")
    try:
        server = make_server(llm, args.model, port=args.port, kb=kb, ui=True)
    except OSError as exc:
        print(f"Cannot use port {args.port} ({exc}). Try --port 8001.", file=sys.stderr)
        return 2
    url = f"http://127.0.0.1:{server.server_port}/"
    mode = "demo mode, no AI model" if args.demo else f"model {args.model}"
    print(f"Chat is open at {url} ({mode}). Ctrl+C to stop.")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "ingest":
        return cmd_ingest(args)
    if args.command == "prompt":
        print(SYSTEM_PROMPT)
        return 0
    if args.command == "chunks":
        return cmd_chunks(args)
    kb = _open_kb(args)
    if kb is None:
        return 2
    if args.command == "ui":
        return cmd_ui(args, kb)
    llm = BudgetedLLM(AnthropicLLM(), Budget(args.max_calls))
    if args.command == "chat":
        try:
            result = run_agent(args.message, llm, model=args.model, kb=kb)
        except BudgetExceeded as exc:
            print(f"Stopped: {exc}", file=sys.stderr)
            return 3
        for call in result.tool_calls:
            print(f"[tool] {call.name} {call.arguments}{' (error)' if call.is_error else ''}")
        print(result.reply)
        return 0
    server = make_server(llm, args.model, args.host, args.port, args.allow_prompt_override, kb=kb)
    print(f"Serving on http://{args.host}:{args.port} (model {args.model}). Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
