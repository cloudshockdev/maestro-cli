# maestro-cli

A minimal, runnable sample CLI demonstrating the **Project Maestro** pattern: keep frontier models focused on synthesis and judgment, while deterministic Python handles file plumbing, ingestion, triage, and cloud mirroring.

> This is a sanitized reference skeleton with **stubbed cloud adapters** and sample fixtures. No Google Drive credentials or live cloud APIs are required to run it.

## Core Principles

- **Local iron is canonical:** Plain Markdown tracked in `git` is the system of record.
- **Two-zone cloud model:** Cloud storage is split into a writeable *intake* folder and a read-only *mirror*.
- **Preview by default:** Every command performs a read-only dry run unless `--execute` is explicitly passed.
- **One doorway:** Both human operators and IDE agents invoke the exact same CLI.

## Commands

| Command | Purpose |
| --- | --- |
| `maestro-cli gdoc2md` | Pull stubbed cloud docs, convert to local Markdown with frontmatter, and verify persistence before removing the source. |
| `maestro-cli cloud-ingest` | Validate incoming notes from the cloud intake zone, hash content for idempotency, and land them in `inbox/`. |
| `maestro-cli triage apply` | Apply decisions (`project`, `knowledge`, `archive`) from `triage-board.md` to local `inbox/` items. |
| `maestro-cli cloud-syndicate` | Mirror approved local Markdown files one-way to the read-only cloud zone. |

## Quick Start

Requires Python 3.10+. Zero external runtime dependencies.

```bash
# Run directly with PYTHONPATH=src (no install required)
PYTHONPATH=src python -m maestro_cli triage apply --workspace fixtures/sample-workspace

# Or install in editable mode
pip install -e .
maestro-cli triage apply --workspace fixtures/sample-workspace
```

### Example Output (Preview by Default)

```text
$ maestro-cli triage apply --workspace fixtures/sample-workspace
[DRY RUN] Would apply:
  2026-12-15 | Sample Architecture Deepdive | archive | inbox/sample-deepdive.md
[DRY RUN] Would archive to:
  inbox/sample-deepdive.md -> archive/inbox/sample-deepdive.md
Summary: would_prune=1, would_archive=1, would_move=0
Pass --execute to perform these changes.
```

## Replacing the Stub Adapter

Cloud interactions live behind the `CloudAdapter` interface in `src/maestro_cli/adapters.py`. Swap `LocalStubAdapter` for your preferred provider (Google Drive, S3, WebDAV, etc.) without changing the CLI workflows or safety gates.
