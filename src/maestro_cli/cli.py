"""CLI entrypoint for maestro-cli.

All commands are preview-by-default. Pass --execute to perform writes.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import shutil
import sys

from maestro_cli.adapters import LocalStubAdapter


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _render_markdown(title: str, body: str, source_id: str) -> str:
    digest = _sha256_text(body)
    return (
        "---\n"
        f"title: {title}\n"
        f"source_id: {source_id}\n"
        f"content_hash: {digest}\n"
        "---\n\n"
        f"# {title}\n\n"
        f"{body.strip()}\n"
    )


def cmd_gdoc2md(args: argparse.Namespace) -> int:
    adapter = LocalStubAdapter(Path(args.intake), Path(args.mirror))
    out_dir = Path(args.workspace) / "inbox"
    docs = adapter.list_intake_docs()

    if not docs:
        print("No intake documents found.")
        return 0

    prefix = "" if args.execute else "[DRY RUN] "
    for doc in docs:
        dest = out_dir / f"{doc.doc_id}.md"
        rendered = _render_markdown(doc.title, doc.content, doc.doc_id)
        print(f"{prefix}Would convert {doc.source_path} -> {dest}")
        if args.execute:
            out_dir.mkdir(parents=True, exist_ok=True)
            dest.write_text(rendered, encoding="utf-8")
            # Verify persistence on disk before removing the cloud source.
            if dest.read_text(encoding="utf-8") == rendered:
                adapter.trash_intake_doc(doc, execute=True)
                print(f"Verified on disk and removed stub source: {doc.source_path}")
            else:
                print(f"ERROR: verification failed for {dest}", file=sys.stderr)
                return 1

    if not args.execute:
        print("Pass --execute to perform these changes.")
    return 0


def cmd_cloud_ingest(args: argparse.Namespace) -> int:
    adapter = LocalStubAdapter(Path(args.intake), Path(args.mirror))
    inbox_dir = Path(args.workspace) / "inbox"
    docs = adapter.list_intake_docs()

    if not docs:
        print("No intake notes to ingest.")
        return 0

    prefix = "" if args.execute else "[DRY RUN] "
    ingested = 0
    for doc in docs:
        digest = _sha256_text(doc.content)
        dest = inbox_dir / f"{doc.doc_id}.md"
        print(f"{prefix}Ingest {doc.source_path} (hash={digest}) -> {dest}")
        if args.execute:
            inbox_dir.mkdir(parents=True, exist_ok=True)
            dest.write_text(_render_markdown(doc.title, doc.content, doc.doc_id), encoding="utf-8")
            ingested += 1

    print(f"Summary: {'ingested' if args.execute else 'would_ingest'}={ingested if args.execute else len(docs)}")
    if not args.execute:
        print("Pass --execute to perform these changes.")
    return 0


def cmd_triage_apply(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace)
    board_path = workspace / "triage-board.md"
    if not board_path.exists():
        print(f"ERROR: triage board not found: {board_path}", file=sys.stderr)
        return 1

    would_archive = 0
    would_move = 0
    would_prune = 0
    prefix = "" if args.execute else "[DRY RUN] "

    lines = board_path.read_text(encoding="utf-8").splitlines()
    for line in lines:
        if not line.startswith("|") or line.startswith("| Date") or line.startswith("| ---"):
            continue
        parts = [p.strip() for p in line.strip("|").split("|")]
        if len(parts) < 4:
            continue
        date, title, decision, rel_path = parts[:4]
        decision = decision.lower()
        if decision not in {"archive", "project", "knowledge"}:
            continue

        src = workspace / rel_path
        if decision == "archive":
            dest = workspace / "archive" / rel_path
            would_archive += 1
            would_prune += 1
        elif decision == "project":
            dest = workspace / "projects" / Path(rel_path).name
            would_move += 1
            would_prune += 1
        else:
            dest = workspace / "knowledge" / Path(rel_path).name
            would_move += 1
            would_prune += 1

        print(f"{prefix}Would apply:")
        print(f"  {date} | {title} | {decision} | {rel_path}")
        print(f"{prefix}Would move to:")
        print(f"  {rel_path} -> {dest.relative_to(workspace).as_posix()}")

        if args.execute and src.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dest))

    key = "applied" if args.execute else "would"
    print(f"Summary: {key}_prune={would_prune}, {key}_archive={would_archive}, {key}_move={would_move}")
    if not args.execute:
        print("Pass --execute to perform these changes.")
    return 0


def cmd_cloud_syndicate(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace)
    adapter = LocalStubAdapter(Path(args.intake), Path(args.mirror))
    md_files = sorted(
        p for p in workspace.rglob("*.md") if "archive" not in p.parts
    )

    if not md_files:
        print("No Markdown files found to syndicate.")
        return 0

    prefix = "" if args.execute else "[DRY RUN] "
    for src in md_files:
        rel = src.relative_to(workspace)
        dest = adapter.mirror_file(src, rel, execute=args.execute)
        print(f"{prefix}Mirror {rel.as_posix()} -> {dest}")

    if not args.execute:
        print("Pass --execute to perform these changes.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="maestro-cli",
        description="Deterministic file plumbing for AI agent workflows (preview by default).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--workspace", default="fixtures/sample-workspace", help="Path to local canonical Markdown workspace.")
        p.add_argument("--intake", default="fixtures/sample-cloud-intake", help="Path to stubbed cloud intake folder.")
        p.add_argument("--mirror", default="fixtures/sample-cloud-mirror", help="Path to stubbed read-only cloud mirror folder.")
        p.add_argument("--execute", action="store_true", help="Apply changes. Without this flag, commands run in dry-run mode.")

    p_gdoc = sub.add_parser("gdoc2md", help="Convert stubbed cloud docs into local Markdown.")
    add_common(p_gdoc)
    p_gdoc.set_defaults(func=cmd_gdoc2md)

    p_ingest = sub.add_parser("cloud-ingest", help="Validate and ingest cloud intake notes into local inbox/.")
    add_common(p_ingest)
    p_ingest.set_defaults(func=cmd_cloud_ingest)

    p_triage = sub.add_parser("triage", help="Manage plain-text triage board.")
    triage_sub = p_triage.add_subparsers(dest="triage_cmd", required=True)
    p_apply = triage_sub.add_parser("apply", help="Apply decisions from triage-board.md.")
    add_common(p_apply)
    p_apply.set_defaults(func=cmd_triage_apply)

    p_sync = sub.add_parser("cloud-syndicate", help="One-way mirror local Markdown to the read-only cloud zone.")
    add_common(p_sync)
    p_sync.set_defaults(func=cmd_cloud_syndicate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
