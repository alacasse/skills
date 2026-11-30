#!/usr/bin/env python3
"""Preserve a CV source and extract text into a user-owned workspace.

PDF extraction requires Poppler's pdftotext. All other formats use Python's
standard library. Scanned PDFs need OCR or a user-supplied text transcription.
"""

import argparse
import hashlib
import os
import posixpath
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile


class ImportFailure(Exception):
    pass


def extract_text(source, extension):
    if extension in {".txt", ".md"}:
        try:
            return source.read_bytes().decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ImportFailure("Text must be UTF-8; save a UTF-8 copy and retry.") from exc
    if extension == ".docx":
        try:
            namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            relationship_id = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
            with zipfile.ZipFile(source) as document:
                root = ET.fromstring(document.read("word/document.xml"))
                headers, footers = [], []
                references = list(root.iter(namespace + "headerReference")) + list(root.iter(namespace + "footerReference"))
                if references:
                    relationships = ET.fromstring(document.read("word/_rels/document.xml.rels"))
                    targets = {node.get("Id"): node.get("Target") for node in relationships if node.get("TargetMode") != "External"}
                    seen = set()
                    for reference in references:
                        target = targets[reference.get(relationship_id)]
                        if not target:
                            raise KeyError("Missing document part")
                        part = posixpath.normpath(posixpath.join("word", target)) if not target.startswith("/") else target.lstrip("/")
                        if not part.startswith("word/"):
                            raise KeyError("Invalid document part")
                        if part not in seen:
                            seen.add(part)
                            collection = headers if reference.tag == namespace + "headerReference" else footers
                            collection.append(ET.fromstring(document.read(part)))
            parts = []

            def visit(node):
                if node.tag == namespace + "p" and parts and not parts[-1].endswith("\n"):
                    parts.append("\n")
                if node.tag == namespace + "t":
                    parts.append(node.text or "")
                elif node.tag == namespace + "tab":
                    parts.append("\t")
                elif node.tag in {namespace + "br", namespace + "cr"}:
                    parts.append("\n")
                for child in node:
                    visit(child)
                if node.tag == namespace + "p" and parts and not parts[-1].endswith("\n"):
                    parts.append("\n")

            for part_root in [*headers, root, *footers]:
                visit(part_root)
            return "".join(parts).rstrip("\n")
        except (zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
            raise ImportFailure("Invalid DOCX document; export a text PDF or UTF-8 text copy.") from exc
    try:
        result = subprocess.run(
            ["pdftotext", "-enc", "UTF-8", str(source), "-"],
            capture_output=True, timeout=60, check=False,
        )
    except FileNotFoundError as exc:
        raise ImportFailure("PDF extraction requires Poppler's pdftotext; install Poppler and retry.") from exc
    except subprocess.TimeoutExpired as exc:
        raise ImportFailure("PDF extraction timed out; export a text copy and retry.") from exc
    if result.returncode:
        raise ImportFailure("PDF text extraction failed; check whether the PDF is damaged or password-protected.")
    try:
        return result.stdout.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ImportFailure("PDF extraction produced unreadable text; export a text copy.") from exc


def validate_text(text):
    if not text.strip():
        raise ImportFailure("No readable text was extracted. For a scanned PDF, run OCR separately or save a transcription as UTF-8 .txt and import it.")
    if any(ord(char) < 32 and char not in "\n\r\t\f" for char in text) or "\ufffd" in text:
        raise ImportFailure("Extraction contains unreadable characters; export a clean UTF-8 text copy and import it.")


def publish_once(path, data):
    """Publish complete bytes without replacing an existing source/correction."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(data)
        try:
            os.link(temporary, path)
            return True
        except FileExistsError:
            return False
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def import_cv(source, workspace):
    source = Path(source).expanduser().resolve()
    workspace = Path(workspace).expanduser().resolve()
    skill_root = Path(__file__).resolve().parents[1]
    # The catalog has a CV group; agent installations place skills side by side.
    container = skill_root.parent
    if container.name == "cv" and container.parent.name == "skills":
        container = container.parent
    protected_root = container.parent if container.name == "skills" else skill_root
    if workspace == protected_root or protected_root in workspace.parents:
        raise ImportFailure("Choose a user workspace outside the installed skill directory.")
    extension = source.suffix.lower()
    if extension not in {".pdf", ".docx", ".md", ".txt"}:
        raise ImportFailure("Supported formats: .pdf, .docx, .md, .txt.")
    data = source.read_bytes()
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", source.stem).strip("-")[:60] or "cv"
    destination = workspace / "sources" / (slug + "-" + hashlib.sha256(data).hexdigest())
    if (workspace / "sources").is_symlink() or destination.is_symlink():
        raise ImportFailure("The sources directory and import directory must not be symlinks.")
    resolved_destination = destination.resolve()
    if protected_root == resolved_destination or protected_root in resolved_destination.parents:
        raise ImportFailure("Choose a user workspace outside the installed skill directory.")
    destination.mkdir(parents=True, exist_ok=True)
    original = destination / ("original" + extension)
    publish_once(original, data)
    if original.read_bytes() != data:
        raise ImportFailure("The preserved original differs from the input; nothing was overwritten.")
    extracted = destination / "extracted.txt"
    if not extracted.exists():
        text = extract_text(original, extension)
        validate_text(text)
        publish_once(extracted, text.encode("utf-8"))
    return original, extracted


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--workspace", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        original, extracted = import_cv(args.source, args.workspace)
    except (ImportFailure, OSError) as exc:
        print(f"Import failed: {exc}", file=sys.stderr)
        return 1
    print(f"Original: {original}\nExtracted text: {extracted}\nReview the extraction before updating the career record; existing files were preserved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
