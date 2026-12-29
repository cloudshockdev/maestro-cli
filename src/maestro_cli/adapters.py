"""Stubbed cloud adapter interface and local filesystem simulation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil


@dataclass(frozen=True)
class CloudDocument:
    """Lightweight representation of a document in the cloud intake zone."""

    doc_id: str
    title: str
    content: str
    source_path: Path


class LocalStubAdapter:
    """Simulates a two-zone cloud drive (intake + read-only mirror) on local disk.

    Replace this class with a real provider adapter (Google Drive, S3, etc.)
    when wiring up a production environment.
    """

    def __init__(self, intake_dir: Path, mirror_dir: Path) -> None:
        self.intake_dir = intake_dir
        self.mirror_dir = mirror_dir

    def list_intake_docs(self) -> list[CloudDocument]:
        if not self.intake_dir.exists():
            return []
        docs: list[CloudDocument] = []
        for path in sorted(self.intake_dir.iterdir()):
            if path.is_file():
                docs.append(
                    CloudDocument(
                        doc_id=path.stem,
                        title=path.stem.replace("-", " ").replace("_", " ").title(),
                        content=path.read_text(encoding="utf-8"),
                        source_path=path,
                    )
                )
        return docs

    def trash_intake_doc(self, doc: CloudDocument, *, execute: bool) -> None:
        if execute and doc.source_path.exists():
            doc.source_path.unlink()

    def mirror_file(self, src: Path, relative_dest: Path, *, execute: bool) -> Path:
        dest = self.mirror_dir / relative_dest
        if execute:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
        return dest
