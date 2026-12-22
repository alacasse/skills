"""Shared snapshot validation and exclusive creation."""

from __future__ import annotations

import stat
from pathlib import Path

BUILTIN_ROLES = {
    "architect": "Collaborative software architect for interactive design "
    "and requested design artifacts.",
    "challenger": "Independent reviewer of design guarantees, assumptions "
    "and counterexamples.",
    "experimenter": "Designs controlled comparisons and reports reproducible "
    "observations from explicitly authorized isolated trials.",
    "researcher": "Research partner for investigating questions, checking sources "
    "and synthesizing evidence.",
    "teacher": "Software engineering teacher for guided problem solving, "
    "design exercises and interview practice.",
}


def checked(path: Path) -> Path:
    """Reject redirection including broken symlinks and linked destination files."""
    path = path.expanduser().absolute()
    if ".." in path.parts or any(not c.isprintable() for c in str(path)):
        raise ValueError(f"Use a normalized path: {path!r}")
    for item in (*reversed(path.parents), path):
        try:
            metadata = item.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(metadata.st_mode) or (
            getattr(metadata, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError(f"Refusing symlink: {item}")
        if item != path and not stat.S_ISDIR(metadata.st_mode):
            raise ValueError(f"Expected a directory: {item}")
        if item == path and (
            not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1
        ):
            raise ValueError(f"Expected an unlinked regular file: {item}")
    return path


def read_prompt(path: Path) -> bytes:
    if not path.is_file():
        raise ValueError(f"Expected a role instructions file: {path}")
    prompt = path.read_bytes()
    if not prompt.decode("utf-8-sig").strip() or b"\0" in prompt:
        raise ValueError(f"Provide nonempty UTF-8 role instructions: {path}")
    return prompt


def role_prompt(args) -> bytes:
    """Build a snapshot from trusted, explicit sources without template evaluation."""
    if args.builtin:
        assets = Path(__file__).resolve().parents[2] / "assets"
        sources = [assets / f"{args.builtin}.md", assets / "delegation.md"]
        if args.target != "codex":
            sources.append(assets / "clients" / f"{args.target}.md")
    else:
        sources = [args.prompt]
    sources.extend(args.extra_prompt)
    for path in sources:
        print("prompt source", repr(str(path)))
    return b"\n\n".join(read_prompt(path) for path in sources)


def pending_files(files: dict[Path, bytes]) -> dict[Path, bytes]:
    pending = {}
    for target, content in files.items():
        path = checked(target)
        if path.exists():
            if path.read_bytes() != content:
                raise ValueError(
                    f"Preserve existing file with different content: {path}. "
                    "Review the differences or select a new --name."
                )
            print("ok", path)
        else:
            if (
                path.name == "SKILL.md"
                and path.parent.exists()
                and any(path.parent.iterdir())
            ):
                raise ValueError(f"Existing skill directory: {path.parent}")
            pending[path] = content
    return pending


def write_new(path: Path, content: bytes) -> None:
    """Create a preflighted snapshot without replacing a concurrent install."""
    checked(path).parent.mkdir(parents=True, exist_ok=True)
    with checked(path).open("xb") as out:
        out.write(content)
