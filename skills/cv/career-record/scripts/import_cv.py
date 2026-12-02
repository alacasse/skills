#!/usr/bin/env python3
"""Preserve a CV source and extract text into a user-owned workspace.

PDF extraction requires Poppler's pdftotext. Its pdftohtml tool adds labeled
links when available. Other formats use Python's standard library. Scanned
PDFs need OCR or a user-supplied text transcription.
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


def pdf_link_supplement(source):
    """Keep Poppler's text extraction intact and add its labeled external links."""
    try:
        result = subprocess.run(
            ["pdftohtml", "-q", "-xml", "-i", "-enc", "UTF-8", "-stdout", str(source)],
            capture_output=True, timeout=60, check=False,
        )
        if result.returncode:
            raise ValueError("PDF link extraction failed")
        root = ET.fromstring(result.stdout)
        if root.tag != "pdf2xml":
            raise ValueError("Unexpected PDF link output")
    except (OSError, subprocess.TimeoutExpired, ET.ParseError, ValueError):
        print("Warning: PDF text was extracted, but labeled links could not be read. "
              "Install/check Poppler's pdftohtml and review links in the original PDF.", file=sys.stderr)
        return ""
    links = []
    seen = set()
    for anchor in root.iter("a"):
        target = anchor.get("href", "")
        # Page navigation is emitted as file.html#page. Absolute URI schemes
        # distinguish external destinations reliably in Poppler's XML.
        if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
            continue
        label = " ".join("".join(anchor.itertext()).split())
        pair = (label, target)
        if label and pair not in seen:
            seen.add(pair)
            entry = f"{label} ({target})"
            try:
                validate_text(entry)
            except ImportFailure:
                print("Warning: review an unreadable link in the original PDF.", file=sys.stderr)
                continue
            links.append(entry)
    return "\n\nPDF links:\n" + "\n".join(links) + "\n" if links else ""


def extract_docx(source):
    namespace_uri = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    namespace = "{" + namespace_uri + "}"
    # These vocabularies carry text in WordprocessingML w:t descendants.
    supported_namespaces = {
        namespace_uri,
        "http://schemas.microsoft.com/office/word/2010/wordprocessingShape",
        "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
        "urn:schemas-microsoft-com:vml",
    }
    relationship_id = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    compatibility = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"

    def parse_part(document, name):
        # Requires uses prefixes scoped to each Choice, including local rebindings.
        bindings = {}
        declarations = []
        eligible = set()
        with document.open(name) as handle:
            parser = ET.iterparse(handle, events=("start-ns", "end-ns", "end"))
            for event, node in parser:
                if event == "start-ns":
                    prefix, uri = node
                    declarations.append((prefix, bindings.get(prefix)))
                    bindings[prefix] = uri
                elif event == "end-ns":
                    prefix, previous = declarations.pop()
                    bindings[prefix] = previous
                elif node.tag == compatibility + "Choice":
                    required = node.get("Requires", "").split()
                    if required and all(bindings.get(prefix) in supported_namespaces for prefix in required):
                        eligible.add(node)
                elif node.tag == compatibility + "AlternateContent":
                    selected = next((branch for branch in node if branch in eligible), None)
                    if selected is None:
                        selected = node.find(compatibility + "Fallback")
                    eligible.difference_update(node)
                    node[:] = list(selected) if selected is not None else []
        return parser.root

    def relationships(document, part):
        name = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
        if name not in document.namelist():
            return {}
        return {node.get("Id"): node for node in ET.fromstring(document.read(name))}

    try:
        with zipfile.ZipFile(source) as document:
            root = parse_part(document, "word/document.xml")
            document_relationships = relationships(document, "word/document.xml")
            headers, footers, seen = [], [], set()
            for reference in root.iter():
                if reference.tag not in {namespace + "headerReference", namespace + "footerReference"}:
                    continue
                relationship = document_relationships[reference.get(relationship_id)]
                target = relationship.get("Target")
                if not target or relationship.get("TargetMode") == "External":
                    raise KeyError("Missing document part")
                part = posixpath.normpath(posixpath.join("word", target)) if not target.startswith("/") else target.lstrip("/")
                if not part.startswith("word/"):
                    raise KeyError("Invalid document part")
                if part not in seen:
                    seen.add(part)
                    collection = headers if reference.tag == namespace + "headerReference" else footers
                    collection.append((parse_part(document, part), relationships(document, part)))
            parts = []

            def visit(node, targets):
                if node.tag == namespace + "p" and parts and not parts[-1].endswith("\n"):
                    parts.append("\n")
                if node.tag == namespace + "t":
                    parts.append(node.text or "")
                elif node.tag == namespace + "tab":
                    parts.append("\t")
                elif node.tag in {namespace + "br", namespace + "cr"}:
                    parts.append("\n")
                label_start = len(parts)
                for child in node:
                    visit(child, targets)
                if node.tag == namespace + "hyperlink":
                    if relationship_id in node.attrib:
                        relationship = targets.get(node.get(relationship_id))
                        target = relationship.get("Target") if relationship is not None else None
                    else:
                        anchor = node.get(namespace + "anchor")
                        target = "#" + anchor if anchor else None
                    label = "".join(parts[label_start:])
                    if target and target != label.strip():
                        parts.append(" (" + target + ")" if label else target)
                if node.tag == namespace + "p" and parts and not parts[-1].endswith("\n"):
                    parts.append("\n")

            for part_root, targets in [*headers, (root, document_relationships), *footers]:
                visit(part_root, targets)
            return "".join(parts).rstrip("\n")
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
        raise ImportFailure("Invalid DOCX document; export a text PDF or UTF-8 text copy.") from exc


def extract_text(source, extension):
    if extension in {".txt", ".md"}:
        try:
            return source.read_bytes().decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ImportFailure("Text must be UTF-8; save a UTF-8 copy and retry.") from exc
    if extension == ".docx":
        return extract_docx(source)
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
        if extension == ".pdf":
            text += pdf_link_supplement(original)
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
