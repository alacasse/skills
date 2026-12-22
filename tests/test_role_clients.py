"""Exercise standalone client installs without Codex or installed client tools."""

import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

SKILL = Path(__file__).resolve().parents[1] / "skills/agent-role-setup"


@pytest.fixture
def client_install(tmp_path):
    skill = tmp_path / "isolated skill"
    shutil.copytree(SKILL, skill, ignore=shutil.ignore_patterns("__pycache__"))
    modules = skill / "scripts/role_setup"
    for path in modules.glob("*.py"):
        if path.stem == "codex" or path.stem.startswith(("launch", "project_")):
            path.unlink()
    home = tmp_path / "home"
    home.mkdir()
    project = tmp_path / "project with spaces"
    project.mkdir()
    env = dict(
        os.environ,
        HOME=str(home),
        USERPROFILE=str(home),
        CODEX_HOME=str(tmp_path / "unused codex home"),
        PATH="",
    )

    def run(target, *args, expected=0):
        result = subprocess.run(
            [
                sys.executable,
                "-EsB",
                str(skill / "scripts/install.py"),
                "--target",
                target,
                *map(str, args),
            ],
            cwd=project,
            env=env,
            capture_output=True,
            text=True,
        )
        assert result.returncode == expected, (result.stdout, result.stderr)
        return result

    return run, home, project


def destination(target, scope, home, project, name="architect"):
    if target == "gemini-cli":
        return (project if scope == "project" else home) / f".gemini/roles/{name}.md"
    if target == "claude-code":
        return (project if scope == "project" else home) / f".claude/roles/{name}.md"
    if scope == "project":
        return project / f".agents/agents/{name}.md"
    return home / f".gemini/config/agents/{name}.md"


def options(scope, project):
    return ["--scope", scope] + (["--project", project] if scope == "project" else [])


def launch_command(result):
    lines = [
        line.removeprefix("Launch command: ")
        for line in result.stdout.splitlines()
        if line.startswith("Launch command: ")
    ]
    assert len(lines) == 1
    return shlex.split(lines[0])


@pytest.mark.parametrize("target", ["claude-code", "antigravity", "gemini-cli"])
@pytest.mark.parametrize("scope", ["project", "user"])
def test_preview_apply_status_and_conflict(client_install, target, scope):
    run, home, project = client_install
    args = options(scope, project)
    dest = destination(target, scope, home, project)
    run(target, *args)
    run(target, *args, "--status", expected=1)
    assert not list(home.iterdir())
    assert not list(project.iterdir())
    run(target, *args, "--apply")
    assert dest.is_file()
    before = dest.read_bytes(), dest.stat().st_mtime_ns
    run(target, *args, "--apply")
    run(target, *args, "--status")
    assert (dest.read_bytes(), dest.stat().st_mtime_ns) == before
    assert not list((project if scope == "user" else home).iterdir())
    assert not (home.parent / "unused codex home").exists()
    dest.write_bytes(b"User edited instructions\n")
    for mode in [[], ["--apply"], ["--status"]]:
        run(target, *args, *mode, expected=1)
        assert dest.read_bytes() == b"User edited instructions\n"


@pytest.mark.parametrize("target", ["claude-code", "antigravity", "gemini-cli"])
def test_custom_prompt_and_launch_arguments_are_literal(client_install, target):
    run, home, project = client_install
    prompt = project.parent / "prompt $(touch UNWANTED).md"
    content = (
        "Vérifie l’API.\r\n---\r\nname: injected\r\n$(touch UNWANTED); & |\r\n".encode()
    )
    prompt.write_bytes(content)
    title = "Révision d'API $(touch UNWANTED); & |"
    result = run(
        target,
        *options("project", project),
        "--name",
        "api-check",
        "--title",
        title,
        "--prompt",
        prompt,
        "--apply",
    )
    dest = destination(target, "project", home, project, "api-check")
    data = dest.read_bytes()
    if target == "claude-code":
        assert data == content
        assert launch_command(result) == [
            "claude",
            "--system-prompt-file",
            str(dest.absolute()),
            f"--name={title}",
        ]
    elif target == "gemini-cli":
        assert data == content
        assert launch_command(result) == [
            f"GEMINI_SYSTEM_MD={dest.absolute()}",
            "gemini",
        ]
    else:
        opening, metadata, body = data.split(b"---\n", 2)
        assert opening == b""
        fields = yaml.safe_load(metadata)
        assert set(fields) == {"name", "description", "mainAgent", "subagent"}
        assert fields["name"] == "api-check"
        assert title in fields["description"]
        assert fields["mainAgent"] is True
        assert fields["subagent"] is False
        assert body == content
        assert launch_command(result) == ["agy", "--agent", "api-check"]
    assert not list(project.rglob("UNWANTED"))
    assert not list(home.iterdir())


@pytest.mark.parametrize("target", ["claude-code", "antigravity", "gemini-cli"])
def test_rejects_invalid_scope_and_codex_options(client_install, target):
    run, home, project = client_install
    invalid = [
        ["--scope", "project"],
        ["--scope", "user", "--project", project],
        ["--scope", "custom"],
        ["--scope", "user", "--name", "../escape"],
        ["--scope", "user", "--name", "custom-without-prompt"],
        ["--scope", "user", "--title", "two\nlines"],
        ["--scope", "user", "--prune"],
        ["--scope", "user", "--no-action"],
        ["--scope", "user", "--sandbox", "workspace-write"],
        ["--scope", "user", "--target", "codex", "--no-action"],
        ["--scope", "user", "--extend"],
        ["--scope", "user", "--all-projects"],
        *[
            ["--scope", "user", flag, "value"]
            for flag in ["--root", "--skills-dir", "--engine", "--sandbox", "--model"]
        ],
    ]
    for args in invalid:
        run(target, *args, "--apply", expected=2)
    assert not list(home.iterdir())
    assert not list(project.iterdir())
    for root in [home, project / "missing", project / ".." / project.name]:
        run(target, "--scope", "project", "--project", root, "--apply", expected=1)


@pytest.mark.parametrize("target", ["claude-code", "antigravity", "gemini-cli"])
@pytest.mark.parametrize("unsafe", ["symlink", "hardlink", "directory", "parent-file"])
def test_rejects_unsafe_destination(client_install, target, unsafe):
    run, home, project = client_install
    dest = destination(target, "project", home, project)
    dest.parent.mkdir(parents=True)
    original = project.parent / "existing.md"
    original.write_bytes(b"Keep me\n")
    if unsafe == "symlink":
        dest.symlink_to(original)
    elif unsafe == "hardlink":
        os.link(original, dest)
    elif unsafe == "directory":
        dest.mkdir()
    else:
        dest.parent.rmdir()
        dest.parent.write_bytes(b"Not a directory\n")
    run(target, *options("project", project), "--apply", expected=1)
    assert original.read_bytes() == b"Keep me\n"
    assert not list(home.iterdir())


@pytest.mark.parametrize("target", ["claude-code", "antigravity", "gemini-cli"])
@pytest.mark.parametrize("slug", ["teacher", "researcher", "challenger", "experimenter"])
def test_builtin_uses_its_own_name_and_client_guidance(client_install, target, slug):
    run, home, project = client_install
    args = options("project", project)
    result = run(target, *args, "--builtin", slug, "--apply")
    run(target, *args, "--name", slug, "--status")
    dest = destination(target, "project", home, project, slug)
    assert not destination(target, "project", home, project).exists()
    body = dest.read_bytes()
    command = launch_command(result)
    if target == "antigravity":
        _, metadata, body = body.split(b"---\n", 2)
        fields = yaml.safe_load(metadata)
        assert fields["name"] == slug
        assert slug in fields["description"].lower()
        assert "architect" not in fields["description"].lower()
        assert fields["mainAgent"] is True and fields["subagent"] is False
        assert command == ["agy", "--agent", slug]
    elif target == "claude-code":
        assert command == ["claude", "--system-prompt-file", str(dest), f"--name={slug.title()}"]
    else:
        assert command == [f"GEMINI_SYSTEM_MD={dest}", "gemini"]
    assert body == b"\n\n".join(
        [
            (SKILL / f"assets/{slug}.md").read_bytes(),
            (SKILL / "assets/delegation.md").read_bytes(),
            (SKILL / f"assets/clients/{target}.md").read_bytes(),
        ]
    )


@pytest.mark.parametrize("target", ["claude-code", "antigravity", "gemini-cli"])
@pytest.mark.parametrize("slug", ["architect", "challenger", "experimenter"])
def test_bundled_roles_with_ordered_extras_coexist(client_install, target, slug):
    run, home, project = client_install
    shared = project.parent / "shared.md"
    shared.write_bytes(b"Shared instructions\r\n")
    for flavor in ("model-a", "model-b"):
        extra = project.parent / f"{flavor}.md"
        extra.write_bytes(f"Guidance for {flavor}.\n".encode())
        name = f"{slug}-{flavor}"
        args = [
            *options("project", project),
            "--builtin",
            slug,
            "--name",
            name,
            "--title",
            slug.title(),
            "--extra-prompt",
            shared,
            "--extra-prompt",
            extra,
        ]
        result = run(target, *args, "--apply")
        dest = destination(target, "project", home, project, name)
        expected = b"\n\n".join(
            [
                (SKILL / f"assets/{slug}.md").read_bytes(),
                (SKILL / "assets/delegation.md").read_bytes(),
                (SKILL / f"assets/clients/{target}.md").read_bytes(),
                shared.read_bytes(),
                extra.read_bytes(),
            ]
        )
        data = dest.read_bytes()
        assert (
            data if target != "antigravity" else data.split(b"---\n", 2)[2]
        ) == expected
        before = data, dest.stat().st_mtime_ns
        run(target, *args, "--apply")
        run(target, *args, "--status")
        assert (dest.read_bytes(), dest.stat().st_mtime_ns) == before
        if target == "gemini-cli":
            assert launch_command(result) == [
                f"GEMINI_SYSTEM_MD={dest.absolute()}",
                "gemini",
            ]
        if target == "claude-code":
            assert launch_command(result) == [
                "claude",
                "--system-prompt-file",
                str(dest.absolute()),
                f"--name={slug.title()}",
            ]
        extra.write_text("Revised guidance")
        run(target, *args, "--status", expected=1)
        run(target, *args, "--apply", expected=1)
        assert dest.read_bytes() == data


@pytest.mark.parametrize("target", ["claude-code", "antigravity", "gemini-cli"])
@pytest.mark.parametrize("slug", ["custom", "architect", "challenger", "experimenter"])
def test_custom_prompt_has_only_explicit_extras(client_install, target, slug):
    run, home, project = client_install
    prompt = project.parent / "custom.md"
    prompt.write_bytes(b"Custom\r\n")
    (prompt.parent / f"{target}.md").write_bytes(b"Must not be included")
    extra = project.parent / "extra.md"
    extra.write_bytes(b"Explicit\r\n")
    args = options("project", project)
    custom = ("--name", slug, "--prompt", prompt, "--extra-prompt", extra)
    run(target, *args, *custom, "--apply")
    dest = destination(target, "project", home, project, slug)
    data = dest.read_bytes()
    if slug != "custom":
        run(target, *args, "--builtin", slug, "--apply", expected=1)
        assert dest.read_bytes() == data
        run(target, *args, *custom, "--status")
    assert (data if target != "antigravity" else data.split(b"---\n", 2)[2]) == (
        b"\n\n".join([prompt.read_bytes(), extra.read_bytes()])
    )
