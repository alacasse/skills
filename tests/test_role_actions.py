"""Git exclusions and bulk linking in temporary Desktop roots."""

import hashlib
import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

PACKAGE = (
    Path(__file__).resolve().parents[1] / "skills/agent-role-setup/scripts/role_setup"
)
spec = importlib.util.spec_from_file_location("role_setup", PACKAGE / "__init__.py")
with patch.dict(sys.modules, role_setup=importlib.util.module_from_spec(spec)):
    from role_setup import codex
    from role_setup import project_actions as actions
    from role_setup.project_exclude import TARGET, inspect_git


def test_add_action_reuses_only_unmodified_previous_launcher(tmp_path, monkeypatch):
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("CODEX_HOME", str(home))
    launcher = home / "bin/codex-teacher"
    launcher.parent.mkdir(parents=True)
    previous = b"# previous generated launcher\n"
    monkeypatch.setitem(
        codex.PREVIOUS_LAUNCHERS, hashlib.sha256(previous).hexdigest(), "pre-catalog"
    )
    args = SimpleNamespace(
        scope="user", target="codex", builtin="teacher", name="teacher",
        title="Teacher", sandbox="workspace-write", extra_prompt=[], skills_dir=None,
        project=tmp_path / "project", engine=codex.ENGINE, environment=None,
        all_projects=False, no_action=False, apply=True, status=False,
    )
    args.project.mkdir()
    launcher.write_bytes(previous + b"# local edit\n")
    with pytest.raises(ValueError, match="Preserve existing file"):
        codex.install(args)
    assert not (args.project / TARGET).exists()
    assert launcher.read_bytes() == previous + b"# local edit\n"

    launcher.write_bytes(previous)
    with pytest.raises(ValueError, match="previous launcher"):
        codex.install(args)
    assert not (args.project / TARGET).exists()
    assert not (home / "prompts/teacher.md").exists()

    # A complete custom source still supplies the base, even under a built-in name.
    args.builtin = None
    args.prompt = tmp_path / "custom.md"
    args.prompt.write_text("Custom instructions.")
    assert codex.install(args) == 0
    assert (home / "prompts/teacher.md").read_bytes() == args.prompt.read_bytes()
    assert launcher.read_bytes() == previous
    assert "bin/codex-teacher" in (args.project / TARGET).read_text()


def test_previous_prompt_requires_matching_builtin_and_exact_extras(tmp_path, monkeypatch):
    base = b"Previous bundled prompt.\n"
    monkeypatch.setitem(
        codex.PREVIOUS_PROMPTS, "teacher", ((len(base), hashlib.sha256(base).hexdigest()),)
    )
    extra = tmp_path / "extra.md"
    extra.write_bytes(b"User variant.\n")
    args = SimpleNamespace(builtin="teacher", extra_prompt=[extra])
    installed = base + b"\n\n" + extra.read_bytes()
    assert codex.previous_prompt(args, installed)
    assert not codex.previous_prompt(args, base)
    assert not codex.previous_prompt(args, installed + b"\n")
    assert not codex.previous_prompt(args, installed.replace(b"Previous", b"Personal"))
    args.builtin = "architect"
    assert not codex.previous_prompt(args, installed)
    monkeypatch.setitem(
        codex.LEGACY_PROMPTS, "architect", (len(base), hashlib.sha256(base).hexdigest())
    )
    assert not codex.previous_prompt(args, installed)
    assert codex.previous_prompt(args, installed, older_shortcut=True)


@pytest.fixture
def projects(tmp_path, monkeypatch):
    home = tmp_path / "home"
    source = home / "role-setup/environment.toml"
    source.parent.mkdir(parents=True)
    source.write_text("actions = []\n")
    roots = {}

    async def discover(requested_home, engine):
        assert requested_home == home
        assert engine == "fake-codex"
        return roots.copy()

    monkeypatch.setattr(actions, "desktop_roots", discover)

    def run(*options, expected=0):
        assert (
            actions.sync(
                home,
                source,
                engine="fake-codex",
                dry_run="--dry-run" in options,
                status="--status" in options,
                prune="--prune" in options,
            )
            == expected
        )

    return home, roots, run


def make_repo(root):
    subprocess.run(["git", "init", "-q", root], check=True)
    return root / ".git/info/exclude"


def test_existing_environments_ambiguous_and_redirected_roots_are_skipped(
    projects, tmp_path
):
    home, roots, run = projects
    for name in ("local", "ambiguous", "redirect", "alternative", "foreign"):
        p = tmp_path / name
        p.mkdir()
        roots[p] = {name}
    roots[tmp_path / "ambiguous"].add("other")
    (tmp_path / "redirect/.codex").symlink_to(home, target_is_directory=True)
    for name in ("local", "alternative", "foreign"):
        dest = tmp_path / name / TARGET
        dest.parent.mkdir(parents=True)
        if name == "foreign":
            dest.symlink_to("missing")
        else:
            (dest if name == "local" else dest.with_name("other.toml")).write_text(
                "user"
            )
    run()
    assert (tmp_path / "local" / TARGET).read_text() == "user"
    assert (tmp_path / "foreign" / TARGET).readlink() == Path("missing")
    assert not (tmp_path / "alternative" / TARGET).exists()
    assert not (home / "environments").exists()
    assert not actions.inventory(home)


def test_nested_projects_get_independent_links_and_keep_existing_ignore(
    projects, tmp_path
):
    home, roots, run = projects
    outer = tmp_path / "parent"
    inner = outer / "child"
    inner.mkdir(parents=True)
    exclude = make_repo(outer)
    exclude.write_text("/.codex/\n")
    roots.update({outer: {"p1"}, inner: {"p2"}})
    run()
    assert all((p / TARGET).is_symlink() for p in roots)
    roots.pop(inner)
    run("--prune")
    assert exclude.read_text() == "/.codex/\n"
    assert not (inner / TARGET).exists()
    assert (outer / TARGET).resolve() == home / "role-setup/environment.toml"


def test_no_exposed_link_when_gitignore_overrides_exclusion(projects, tmp_path):
    home, roots, run = projects
    root = tmp_path / "repo"
    exclude = make_repo(root)
    before = exclude.read_bytes()
    (root / ".gitignore").write_text("!/.codex/environments/environment.toml\n")
    roots[root] = {"p"}
    run(expected=1)
    assert not (root / TARGET).exists()
    assert exclude.read_bytes() == before
    assert not actions.inventory(home)


def test_round_trip_status_prune_and_changed_link(projects, tmp_path):
    home, roots, run = projects
    root = tmp_path / "project"
    exclude = make_repo(root)
    before = exclude.read_bytes()
    roots[root] = {"one"}
    target = root / TARGET
    run("--dry-run")
    run("--status", expected=1)
    assert not target.parent.exists()
    assert not (home / actions.STATE).exists()
    assert exclude.read_bytes() == before
    run()
    snapshot = (
        (home / actions.STATE).read_bytes(),
        exclude.read_bytes(),
        target.lstat().st_ino,
    )
    run()
    run("--status")
    assert snapshot == (
        (home / actions.STATE).read_bytes(),
        exclude.read_bytes(),
        target.lstat().st_ino,
    )
    other = tmp_path / "other"
    other.mkdir()
    roots.clear()
    roots[other] = {"two"}
    run("--prune", "--status")
    run("--prune", "--dry-run")
    assert target.is_symlink()
    run("--prune")
    assert not target.is_symlink()
    assert exclude.read_bytes() == before
    assert not actions.inventory(home)
    assert not (other / TARGET).exists()


def test_changed_link_and_empty_discovery_preserved(projects, tmp_path):
    home, roots, run = projects
    root = tmp_path / "project"
    root.mkdir()
    roots[root] = {"one"}
    run()
    roots.clear()
    with pytest.raises(ValueError, match="no roots"):
        run("--prune")
    other = tmp_path / "other"
    other.mkdir()
    roots[other] = {"two"}
    target = root / TARGET
    target.unlink()
    target.symlink_to("user-target")
    run("--prune")
    assert target.readlink() == Path("user-target")


@pytest.mark.parametrize("kind", ["symlink", "hardlink", "directory"])
def test_inventory_redirect_rejected(projects, tmp_path, kind):
    home, roots, run = projects
    inventory = home / actions.STATE
    unrelated = tmp_path / "unrelated"
    unrelated.write_text("{}")
    if kind == "symlink":
        inventory.symlink_to(unrelated)
    elif kind == "hardlink":
        os.link(unrelated, inventory)
    else:
        inventory.mkdir()
    with pytest.raises(ValueError, match="Unsafe project inventory"):
        run()
    assert unrelated.read_text() == "{}"


def test_missing_source_rejected_except_dry_run(projects, tmp_path):
    home, roots, run = projects
    (home / "role-setup/environment.toml").unlink()
    root = tmp_path / "project"
    root.mkdir()
    roots[root] = {"one"}
    with pytest.raises(ValueError, match="Missing shared"):
        run()
    run("--dry-run")
    assert not (root / TARGET).is_symlink()


def git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    return tmp_path


def test_non_git_is_read_only(tmp_path):
    assert inspect_git(tmp_path) is None
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("existing", [b"", b"# unrelated", b"# unrelated\n"])
def test_owned_exclusion_round_trip(repo, existing):
    path = repo / ".git/info/exclude"
    path.write_bytes(existing)
    entry = inspect_git(repo)
    assert path.read_bytes() == existing
    assert not entry.managed
    assert entry.add()
    assert not entry.add()
    assert inspect_git(repo).managed
    assert inspect_git(repo).ignored
    assert entry.remove()
    assert path.read_bytes() == existing
    assert not entry.remove()


def test_tracked_deleted_file(repo):
    target = repo / ".codex/environments/environment.toml"
    target.parent.mkdir(parents=True)
    target.write_text("hello")
    git(repo, "add", str(target))
    target.unlink()
    entry = inspect_git(repo)
    assert entry.tracked
    with pytest.raises(ValueError, match="tracked"):
        entry.add()


def test_nested_literal_project(repo):
    root = repo / "nested [x]* space"
    root.mkdir()
    inspect_git(root).add()
    assert inspect_git(root).ignored
    sibling = repo / "nested xxxxx space"
    sibling.mkdir()
    assert not inspect_git(sibling).ignored
    assert not inspect_git(repo).ignored


def test_symlink_exclude_rejected(repo, tmp_path):
    path = repo / ".git/info/exclude"
    path.unlink()
    destination = tmp_path / "unrelated"
    destination.write_text("keep")
    path.symlink_to(destination)
    with pytest.raises(ValueError, match="symlink"):
        inspect_git(repo)
    assert destination.read_text() == "keep"


def test_symlink_info_rejected(repo):
    info = repo / ".git/info"
    (info / "exclude").unlink()
    info.rmdir()
    redirected = repo / "redirected"
    redirected.mkdir()
    info.symlink_to(redirected)
    with pytest.raises(ValueError, match="symlink"):
        inspect_git(repo)


def test_foreign_block_rejected(repo):
    path = repo / ".git/info/exclude"
    entry = inspect_git(repo)
    path.write_text(entry._begin + "\n/foreign\n")
    with pytest.raises(ValueError, match="Conflicting"):
        inspect_git(repo)


def test_git_environment_does_not_redirect(repo, tmp_path, monkeypatch):
    other = tmp_path / "other"
    other.mkdir()
    git(other, "init", "-q")
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(other))
    assert inspect_git(repo).path == repo / ".git/info/exclude"


def test_worktree_uses_common_exclude(repo, tmp_path):
    git(
        repo,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "--allow-empty",
        "-qm",
        "init",
    )
    linked = tmp_path / "linked"
    git(repo, "worktree", "add", "-q", str(linked))
    entry = inspect_git(linked)
    assert entry.path == repo / ".git/info/exclude"
    entry.add()
    assert inspect_git(linked).ignored


def test_independent_blocks_preserve_each_other(repo):
    first = repo / "first"
    second = repo / "second"
    first.mkdir()
    second.mkdir()
    a, b = inspect_git(first), inspect_git(second)
    a.add()
    b.add()
    assert inspect_git(first).managed
    assert inspect_git(second).managed
    a.remove()
    assert not inspect_git(first).ignored
    assert inspect_git(second).ignored
    assert inspect_git(second).managed


def test_hardlink_exclude_rejected(repo):
    source = repo / ".git/info/exclude"
    unrelated = repo / "unrelated"
    os.link(source, unrelated)
    before = unrelated.read_bytes()
    with pytest.raises(ValueError, match="regular"):
        inspect_git(repo)
    assert unrelated.read_bytes() == before


def test_symlink_replacement_before_mutation_is_rejected(repo):
    entry = inspect_git(repo)
    unrelated = repo / "unrelated"
    unrelated.write_text("preserve")
    entry.path.unlink()
    entry.path.symlink_to(unrelated)
    with pytest.raises(ValueError, match="symlink"):
        entry.add()
    assert unrelated.read_text() == "preserve"


def test_previous_architect_launcher_requires_a_matching_old_snapshot(tmp_path, monkeypatch):
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("CODEX_HOME", str(home))
    args = SimpleNamespace(
        scope="user", target="codex", builtin="architect", name="architect",
        title="Architect", sandbox="workspace-write", extra_prompt=[], skills_dir=None,
        project=tmp_path / "project", engine=codex.ENGINE, environment=None,
        all_projects=False, no_action=True, apply=True, status=False,
    )
    args.project.mkdir()
    assert codex.install(args) == 0
    launcher = home / "bin/codex-architect"
    prompt = home / "prompts/architect.md"
    old_script = b"# old profile launcher\n"
    monkeypatch.setitem(
        codex.PREVIOUS_LAUNCHERS, hashlib.sha256(old_script).hexdigest(), "profile marker"
    )
    launcher.write_bytes(old_script)
    args.no_action = False
    with pytest.raises(ValueError, match="previous launcher"):
        codex.install(args)
    assert not (args.project / TARGET).exists()

    old_prompt = Path(__file__).parent / "fixtures/role-prompts/architect-f7c8d31.txt"
    prompt.write_bytes(old_prompt.read_bytes())
    assert codex.install(args) == 0
    assert launcher.read_bytes() == old_script
    assert prompt.read_bytes() == old_prompt.read_bytes()
    assert "bin/codex-architect" in (args.project / TARGET).read_text()
