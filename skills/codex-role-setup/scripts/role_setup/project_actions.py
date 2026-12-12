"""Opt-in distribution of the shared Desktop environment to local projects."""

from __future__ import annotations

import asyncio
import json
import os
import stat
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from .launch import app_server
from .project_exclude import TARGET, GitExclude, inspect_git

STATE = Path("role-setup/projects.json")


@dataclass(frozen=True)
class Record:
    source: str
    exclude: str | None = None


def guard_inventory(path: Path) -> None:
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        raise ValueError(f"Unsafe project inventory: {path}")


def inventory(home: Path) -> dict[Path, Record]:
    path = home / STATE
    guard_inventory(path)
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError(f"Unsupported project action state: {path}")
    if not isinstance(data.get("projects"), dict):
        raise ValueError(f"Invalid project inventory: {path}")
    result: dict[Path, Record] = {}
    for key, value in data["projects"].items():
        if not isinstance(value, dict) or set(value) - {"source", "exclude"}:
            raise ValueError(f"Invalid project action record: {key}")
        if not isinstance(value.get("source"), str) or (
            value.get("exclude") is not None and not isinstance(value["exclude"], str)
        ):
            raise ValueError(f"Invalid project action record: {key}")
        root = Path(key)
        record = Record(**value)
        if (
            not root.is_absolute()
            or ".." in root.parts
            or not Path(record.source).is_absolute()
        ):
            raise ValueError(f"Invalid project action record: {key}")
        result[root] = record
    return result


def save(home: Path, records: dict[Path, Record]) -> None:
    path = home / STATE
    guard_inventory(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data: dict[str, object] = {
        "schema_version": 1,
        "projects": {str(k): asdict(v) for k, v in records.items()},
    }
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as out:
        json.dump(data, out, sort_keys=True, indent=2)
        out.write("\n")
    Path(out.name).replace(path)


async def desktop_roots(home: Path, engine: str) -> dict[Path, set[str]]:
    async with app_server(home, engine=engine) as server:
        return await server.project_roots()


def existing_environment(root: Path) -> bool:
    # Desktop can inherit setup and actions up to the Git boundary. Don't
    # change which environment it selects, even for a different TOML filename.
    for folder in (root, *root.parents):
        environments = folder / TARGET.parent
        if environments.is_dir() and any(
            p.suffix == ".toml" for p in environments.iterdir()
        ):
            return True
        if (folder / ".git").exists():
            break
    return False


def exclude_key(git: GitExclude) -> str:
    return f"{git.path}\n{git.pattern}"


def sync(
    home: Path,
    source: Path,
    *,
    engine: str,
    dry_run: bool,
    status: bool,
    prune: bool,
) -> int:
    if not source.is_file() and not dry_run:
        raise ValueError(f"Missing shared role environment: {source}")
    records = inventory(home)
    roots = asyncio.run(desktop_roots(home, engine))
    if not roots and records and prune:
        raise ValueError("Desktop returned no roots. Refusing to prune all projects.")
    counts: Counter[str] = Counter()

    def report(label: str, root: Path, detail: str = "") -> None:
        counts[label] += 1
        print(f"{label:<10} {root} {detail}".rstrip())

    # Link nested projects first so a newly installed parent cannot shadow them.
    for root in sorted(roots.keys() | records.keys(), key=lambda p: (-len(p.parts), p)):
        target = root / TARGET
        prior = records.get(root)
        try:
            if (
                not root.is_dir()
                or root.resolve() != root
                or root in (Path.home(), home, Path("/"))
            ):
                report("skip", root, "missing, redirected or reserved root")
                continue
            if any(
                parent.is_symlink() for parent in (target.parent, target.parent.parent)
            ):
                report("skip", root, "redirected environment directory")
                continue
            if root in roots and len(roots[root]) != 1:
                report("skip", root, "ambiguous Desktop project")
                continue
            linked = target.is_symlink()
            if linked or target.exists():
                if prior is None or not linked or os.readlink(target) != prior.source:
                    report("preserve", root, "existing environment or changed link")
                    continue
            if root in roots and not linked and existing_environment(root):
                report("preserve", root, "another environment is available")
                continue
            git = inspect_git(root)
            if git and git.tracked:
                report("preserve", root, "environment path is in the Git index")
                continue
            if prior and prior.source != str(source):
                report("preserve", root, "recorded source differs")
                continue
            if root not in roots:
                assert prior is not None
                if not prune:
                    report("stale", root)
                    continue
                if prior.exclude and (not git or prior.exclude != exclude_key(git)):
                    report("preserve", root, "Git repository changed")
                    continue
                if not (dry_run or status):
                    if linked:
                        target.unlink()
                    if (
                        git
                        and prior.exclude
                        and not any(
                            other != root and rec.exclude == prior.exclude
                            for other, rec in records.items()
                        )
                    ):
                        git.remove()
                    del records[root]
                    save(home, records)
                report("prune", root)
                continue
            if prune:
                continue
            need_exclude = git is not None and not git.ignored
            exclusion = (
                exclude_key(git) if git and (need_exclude or git.managed) else None
            )
            record = Record(str(source), exclusion)
            if linked and prior == record and not need_exclude:
                report("ok", root)
                continue
            if not (dry_run or status):
                added = False
                created = False
                try:
                    if git and need_exclude:
                        added = git.add()
                        checked = inspect_git(root)
                        if not checked or not checked.ignored:
                            raise ValueError("Git does not honor the local exclusion")
                    if not linked:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.symlink_to(source)
                        created = True
                    save(home, {**records, root: record})
                    records[root] = record
                except (OSError, ValueError):
                    if (
                        created
                        and target.is_symlink()
                        and os.readlink(target) == str(source)
                    ):
                        target.unlink()
                    if added and git:
                        git.remove()
                    raise
            label = (
                ("update" if linked else "link")
                if not status
                else ("drift" if linked else "missing")
            )
            report(label, root, "+ Git exclude" if need_exclude else "")
        except (OSError, ValueError) as error:
            report("error", root, str(error))
    print(
        "Desktop roots:",
        len(roots),
        " ".join(f"{k}={v}" for k, v in sorted(counts.items())),
    )
    return int(
        bool(counts["error"] or (status and (counts["missing"] or counts["drift"])))
    )
