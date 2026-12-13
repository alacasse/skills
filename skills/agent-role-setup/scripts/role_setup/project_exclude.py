"""Manage one explicitly owned, repository-local Git exclusion."""

from __future__ import annotations

import hashlib
import os
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path

TARGET = Path(".codex/environments/environment.toml")
# Keep the original markers so existing Codex exclusions remain removable.
_BEGIN = "# BEGIN codex-role-setup project environment exclusion"
_END = "# END codex-role-setup project environment exclusion"


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        LC_ALL="C",
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_TERMINAL_PROMPT="0",
    )
    return subprocess.run(
        ["git", "-c", "core.fsmonitor=false", "-C", str(root), *args],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _read(path: Path) -> bytes:
    # Do not follow a redirected info directory or exclude file.
    for parent in (path.parent, path):
        try:
            mode = parent.lstat().st_mode
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(mode):
            raise ValueError(f"Refusing symlink: {parent}")
        if parent == path and (not stat.S_ISREG(mode) or parent.lstat().st_nlink != 1):
            raise ValueError(f"Not a regular exclude file: {path}")
        if parent != path and not stat.S_ISDIR(mode):
            raise ValueError(f"Not a directory: {parent}")
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return b""


@dataclass
class GitExclude:
    path: Path
    pattern: str
    tracked: bool
    ignored: bool
    managed: bool

    @property
    def _block(self) -> bytes:
        return f"\n{self._begin}\n{self.pattern}\n{self._end}\n".encode()

    @property
    def _begin(self) -> str:
        return _BEGIN + " " + hashlib.sha256(self.pattern.encode()).hexdigest()[:16]

    @property
    def _end(self) -> str:
        return _END + " " + hashlib.sha256(self.pattern.encode()).hexdigest()[:16]

    def _current(self) -> bytes:
        data = _read(self.path)
        # Refuse malformed or foreign blocks rather than guessing ownership.
        remainder = data.replace(self._block, b"")
        if self._begin.encode() in remainder or self._end.encode() in remainder:
            raise ValueError(
                f"Conflicting agent-role-setup exclusion block: {self.path}"
            )
        return data

    def _write(self, before: bytes, after: bytes) -> None:
        self.path.parent.mkdir(parents=False, exist_ok=True)
        directory = os.open(
            self.path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        )
        try:
            descriptor = os.open(
                self.path.name,
                os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW,
                0o666,
                dir_fd=directory,
            )
            try:
                metadata = os.fstat(descriptor)
                if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
                    raise ValueError(f"Unsafe exclude file: {self.path}")
                with os.fdopen(descriptor, "r+b", closefd=False) as stream:
                    if stream.read() != before:
                        raise ValueError("Git exclude changed during update")
                    stream.seek(0)
                    stream.write(after)
                    stream.truncate()
            finally:
                os.close(descriptor)
        finally:
            os.close(directory)

    def add(self) -> bool:
        if self.tracked:
            raise ValueError("Refusing to exclude a tracked environment file")
        data = self._current()
        if self._block in data:
            self.managed = True
            return False
        # Leading newline belongs to our block, allowing exact removal even if
        # the existing file had no final newline.
        addition = self._block
        self._write(data, data + addition)
        self.managed = True
        self.ignored = True
        return True

    def remove(self) -> bool:
        data = self._current()
        if self._block not in data:
            return False
        self._write(data, data.replace(self._block, b""))
        self.managed = False
        return True


def inspect_git(root: Path) -> GitExclude | None:
    """Inspect without writes. Raise on unsafe paths or unexpected Git errors."""
    if any(c in str(root) for c in "\n\r\0"):
        raise ValueError("Unsafe project path")
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"Not a project directory: {root}")
    result = _git(root, "rev-parse", "--show-toplevel")
    if result.returncode:
        if "not a git repository" in result.stderr.lower():
            return None
        raise ValueError(result.stderr.strip() or "Cannot inspect Git repository")
    top = Path(result.stdout.rstrip("\n")).resolve(strict=True)
    relative = root.relative_to(top) / TARGET
    name = relative.as_posix()
    if any(c in name for c in "\n\r\0"):
        raise ValueError("Unsafe project path")
    # Gitignore metacharacters must describe the literal project directory.
    pattern = "/" + "".join("\\" + c if c in "\\*?[]!# " else c for c in name)
    common = _git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if common.returncode:
        raise ValueError(common.stderr.strip())
    if (top / ".git").is_symlink():
        raise ValueError(f"Refusing redirected .git directory: {top}")
    path = Path(common.stdout.rstrip("\n")).resolve(strict=True) / "info" / "exclude"
    data = _read(path)
    tracked = _git(top, "ls-files", "--error-unmatch", "--", f":(literal){name}")
    if tracked.returncode not in (0, 1):
        raise ValueError(tracked.stderr.strip())
    ignored = _git(top, "check-ignore", "--quiet", "--", name)
    if ignored.returncode not in (0, 1):
        raise ValueError(ignored.stderr.strip())
    entry = GitExclude(
        path, pattern, tracked.returncode == 0, ignored.returncode == 0, False
    )
    entry._current()
    entry.managed = entry._block in data
    return entry
