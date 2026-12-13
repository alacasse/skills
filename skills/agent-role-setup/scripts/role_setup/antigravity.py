"""Generate a primary-only Antigravity agent in a standard discovery folder."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path

from .files import BUILTIN_ROLES, checked


def discovery_roots(project: Path | None) -> Iterator[Path]:
    yield Path.home() / ".gemini/config"
    if project is None:
        return
    # Outside a repository only the workspace itself participates in discovery.
    folders = (project, *project.parents)
    boundary = next((p for p in folders if (p / ".git").exists()), project)
    for folder in folders:
        for name in (".agents", ".agent", "_agents", "_agent"):
            yield folder / name
        if folder == boundary:
            break


def declares_name(path: Path, slug: str) -> bool:
    """Also catch ordinary scalar names in files named after something else."""
    with checked(path).open(encoding="utf-8-sig") as source:
        if source.readline().strip() != "---":
            return False
        for line in source:
            if line.rstrip() == "---":
                break
            if re.fullmatch(
                rf"""['"]?name['"]?\s*:\s*['"]?{slug}['"]?(?:\s+#.*)?\s*""", line
            ):
                return True
    return False


def check_conflicts(project: Path | None, target: Path, slug: str) -> None:
    if slug in {"research", "browser", "self"}:
        raise ValueError(f"Built-in Antigravity agent: {slug}. Choose another --name")
    for root in discovery_roots(project):
        directory = root / "agents"
        # Check both native layouts before traversing any discovery directory.
        for path in (directory / f"{slug}.md", directory / slug / "agent.md"):
            if checked(path).exists() and path != target:
                raise ValueError(f"Conflicting agent: {path}. Choose another --name")
        if (root / "agents.json").exists():
            print("Review additional agents from", root / "agents.json")
        if not directory.exists():
            continue
        for entry in directory.iterdir():
            if entry.is_symlink():
                raise ValueError(f"Refusing symlink in agent discovery: {entry}")
            if entry.is_dir():
                entry = entry / "agent.md"
            if entry == target or entry.suffix != ".md" or not entry.exists():
                continue
            if declares_name(entry, slug):
                raise ValueError(
                    f"Conflicting agent name in {entry}. Choose another --name"
                )
    print("Verify the effective agent in the intended workspace with agy agents.")
    if project is None:
        print("Workspace agents can override a personal agent of the same name.")


def agent_file(args, prompt: bytes) -> tuple[Path, bytes, str]:
    root = args.project / ".agents" if args.project else Path.home() / ".gemini/config"
    path = checked(root / "agents" / f"{args.name}.md")
    check_conflicts(args.project, path, args.name)
    summary = BUILTIN_ROLES.get(args.builtin, "Custom primary conversation role.")
    description = f"{args.title} — {summary}"
    # JSON strings are quoted YAML scalars, including slugs such as 'on' or 'null'.
    header = (
        f"---\nname: {json.dumps(args.name)}\n"
        f"description: {json.dumps(description, ensure_ascii=False)}\n"
        "mainAgent: true\nsubagent: false\n---\n"
    )
    return path, header.encode() + prompt, f"agy --agent {args.name}"
