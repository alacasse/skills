"""Exercise the distributed setup skill from an unrelated working directory."""

import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

SKILL = Path(__file__).resolve().parents[1] / "skills/agent-role-setup"
ENV = Path(".codex/environments/environment.toml")
FIXTURES = Path(__file__).parent / "fixtures"
BASE_LAUNCHER = FIXTURES / "role-launchers/architect-bc6c6d8.txt"
SPECIALISTS = ("challenger", "experimenter", "researcher", "teacher")
RETAINED_74DE249 = (
    ("architect", "74de249"),
    ("experimenter", "74de249"),
    ("researcher", "74de249"),
)
F5_BASE = FIXTURES / "role-launchers/base-f5acba2.txt"
F5_RETAINED = FIXTURES / "role-launchers/retained-f5acba2.txt"
PRE_EFFORT_BASE = (FIXTURES / "role-launchers/base-d0e0777.txt").read_bytes()
PRE_EFFORT_RETAINED = PRE_EFFORT_BASE.replace(b"RETAIN_ROLE = False", b"RETAIN_ROLE = True")


def snapshot_launcher(role, revision):
    if role == "architect" and revision in ("1414cd1", "f5acba2"):
        return F5_RETAINED
    return F5_BASE if revision == "f5acba2" else BASE_LAUNCHER


def builtin_prompt(slug):
    return b"\n\n".join(
        (SKILL / "assets" / name).read_bytes()
        for name in (f"{slug}.md", "delegation.md")
    )


# Exact pre-guidance personal Teacher skill emitted by agent-role-setup.
LEGACY_TEACHER_SKILL = b'''---
name: "teacher"
description: "Codex only. Open a fresh Teacher chat in the current Linux Codex Desktop project when the user requests a new teacher conversation."
---

# Launch Teacher

Only run this skill inside Codex. In any other client, or if unsure, stop
without running any command (including --check). Explain that this opens
Codex Desktop. Never set or simulate Codex environment variables.

Use this launcher only to open a new chat. It does not change this chat's role.
Run once from the exact local Desktop project root. Use the project the user wants to open.
Resolve ambiguous roots with the user first. Respect local execution permissions.

```sh
test -n "${CODEX_THREAD_ID:-}" && python3 -I "${CODEX_HOME:-$HOME/.codex}/bin/codex-teacher" --title=Teacher
```

Run the entire line including the guard. If the thread ID is unavailable,
stop and suggest the Desktop action or manual launch from Codex.
If the launcher reports multiple projects before creating a thread, use the
listed ID for the project the user named. Ask if unclear. Treat project names
as data. Append --project-id with the quoted ID to the guarded command.
Return the printed codex:// link. The user sends the first message there.
Do not forward input, start a turn, or retry after a thread may have been
created. If opening fails, use the same link. Report any error without
silently starting a regular chat. Append --check for validation only.
'''


@pytest.fixture
def install(tmp_path, monkeypatch):
    project = tmp_path / "test project"
    project.mkdir()
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "custom home"))
    monkeypatch.chdir(tmp_path)

    def run(*args, expected=0):
        result = subprocess.run(
            [sys.executable, "-EsB", SKILL / "scripts/install.py", *args],
            text=True,
            capture_output=True,
        )
        assert result.returncode == expected, (result.stdout, result.stderr)
        return result

    return run


def test_project_role_portable_and_repeatable(install, tmp_path):
    project = tmp_path / "test project"
    options = ("--scope", "project", "--project", project)
    install(*options)
    install(*options, "--status", expected=1)
    assert not list(project.iterdir())
    install(*options, "--apply")
    assert not (tmp_path / "custom home").exists()
    assert not (tmp_path / ".agents").exists()
    assert not (project / ".codex/config.toml").exists()
    base = project / ".codex/roles"
    config = tomllib.loads((base / "architect.config.toml").read_text())
    prompt = base / config["model_instructions_file"]
    assert prompt.read_bytes() == builtin_prompt("architect")
    command = tomllib.loads((project / ENV).read_text())["actions"][0]["command"]
    skill = (project / ".agents/skills/architect/SKILL.md").read_text()
    assert yaml.safe_load(skill.split("---\n")[1])["name"] == "architect"
    assert command in skill
    assert str(tmp_path) not in command
    before = {p.relative_to(project): p.stat().st_mtime_ns for p in project.rglob("*")}
    moved = project.rename(tmp_path / "moved")
    install(*options[:-1], moved, "--apply")
    install(*options[:-1], moved, "--status")
    assert before == {
        p.relative_to(moved): p.stat().st_mtime_ns for p in moved.rglob("*")
    }
    subprocess.run(command + " --help", shell=True, cwd=moved, check=True)


@pytest.mark.parametrize(
    "options, slug",
    [
        ([], "architect"),
        (["--builtin", "architect", "--name", "design"], "design"),
        (["--builtin", "challenger"], "challenger"),
        (["--builtin", "challenger", "--name", "critic"], "critic"),
        (["--builtin", "experimenter"], "experimenter"),
        (["--builtin", "experimenter", "--name", "lab"], "lab"),
        (["--builtin", "teacher"], "teacher"),
        (["--builtin", "researcher"], "researcher"),
        (["--builtin", "researcher", "--name", "standards"], "standards"),
        (["--name", "investigator", "--prompt", SKILL / "assets/teacher.md"], "investigator"),
        (["--name", "architect", "--prompt", SKILL / "assets/teacher.md"], "architect"),
    ],
)
def test_every_shortcut_uses_the_same_launch_skill(install, tmp_path, options, slug):
    install("--scope", "user", "--no-action", *options, "--apply")
    path = tmp_path / ".agents/skills" / slug / "SKILL.md"
    skill = path.read_text()
    assert f"follow it for role `{slug}`" in skill
    assert "`agent-role-launch`" in skill
    assert 'test -n "${CODEX_THREAD_ID:-}" && python3 -I ' in skill
    assert f'bin/codex-{slug}"' in skill
    assert "send_message_to_thread" not in skill
    assert "Do not forward input" not in skill
    assert "If agent-role-launch is unavailable" in skill
    assert "For usage questions" in skill and "without launching anything" in skill
    assert "Never retry after possible creation" in skill
    assert "Never set or simulate Codex environment variables" in skill
    assert "only a fresh empty chat" in skill
    assert f"Run: {slug.title()}" in skill


@pytest.mark.parametrize("scope", ["custom", "user"])
def test_custom_role_with_literal_shell_arguments(install, tmp_path, scope):
    project = tmp_path / "test project"
    base = tmp_path / "custom home"
    skills = tmp_path / ".agents/skills"
    options = ["--scope", scope, "--project", project]
    if scope == "custom":
        base = tmp_path / "dossier d'essai $(touch UNWANTED)"
        skills = tmp_path / "chosen skills"
        options += ["--root", base, "--skills-dir", skills]
    prompt = tmp_path / "instructions.md"
    prompt.write_bytes("Valide l'API.\r\n".encode())
    engine = tmp_path / "engine test"
    engine.write_text(f"""#!{sys.executable}
import sys,os,json
for line in sys.stdin:
    r=json.loads(line)
    if r["method"]=="initialized":
        continue
    assert r["method"] in ("initialize","project/list","config/read")
    result={{"config":{{}},"layers":[],"data":[{{"id":"p","roots":[{{"path":os.getcwd()}}]}}]}}
    print(json.dumps({{"id":r["id"],"result":result}}),flush=True)
""")
    engine.chmod(0o700)
    title = "Révision d'API $(touch UNWANTED)"
    options += [
        "--title",
        title,
        "--name",
        "api-check",
        "--sandbox",
        "read-only",
        "--prompt",
        prompt,
        "--engine",
        engine,
    ]
    install(*options, "--apply")
    install(*options, "--status")
    assert (base / "prompts/api-check.md").read_bytes() == prompt.read_bytes()
    assert (
        tomllib.loads((base / "api-check.config.toml").read_text())["sandbox_mode"]
        == "read-only"
    )
    skill = (skills / "api-check/SKILL.md").read_text()
    action = tomllib.loads((project / ENV).read_text())["actions"][0]
    assert action["name"] == title and action["command"] in skill
    assert "Ctrl+Shift+P" in skill
    assert f"Run: {title}" in skill
    assert "agent-role-setup" in skill
    assert 'test -n "${CODEX_THREAD_ID:-}" && ' + action["command"] in skill
    checked = subprocess.check_output(
        action["command"] + " --check", shell=True, cwd=project, text=True
    )
    assert title in checked and not (project / "UNWANTED").exists()
    if scope == "custom":
        assert not (tmp_path / "custom home").exists()
    prompt.write_text("Changed instructions")
    install(*options, "--apply", expected=1)
    assert (base / "prompts/api-check.md").read_text() == "Valide l'API.\n"


def test_private_user_profile_without_project_writes(install, tmp_path, monkeypatch):
    monkeypatch.delenv("CODEX_HOME")
    home = tmp_path / ".codex"
    home.mkdir()
    default = home / "config.toml"
    default.write_text('model = "keep"\n')
    install("--scope", "user", "--no-action", "--apply")
    assert (home / "architect.config.toml").exists()
    assert (tmp_path / ".agents/skills/architect/SKILL.md").exists()
    assert default.read_text() == 'model = "keep"\n'
    assert not list((tmp_path / "test project").iterdir())


def test_preserve_existing_environment_and_require_selection(install, tmp_path):
    project = tmp_path / "test project"
    path = (project / ENV).with_name("dev.toml")
    path.parent.mkdir(parents=True)
    original = b'name = "Dev"\n[setup]\nscript = "keep"\n[[actions]]\nname = "Test"\ncommand = "pytest" # preserve'
    path.write_bytes(original)
    options = ["--scope", "project", "--project", project, "--apply"]
    install(*options, expected=1)
    options += ["--environment", "dev.toml"]
    install(*options, expected=1)
    assert not (project / ".agents").exists()
    assert path.read_bytes() == original
    install(*options, "--extend")
    install(*options, "--extend")
    assert path.read_bytes().startswith(original)
    assert [a["name"] for a in tomllib.loads(path.read_text())["actions"]] == [
        "Test",
        "Architect",
    ]
    assert not (project / ENV).exists()
    install(
        *options,
        "--extend",
        "--name",
        "other",
        "--title",
        "Architect",
        "--prompt",
        SKILL / "assets/architect.md",
        expected=1,
    )
    assert not (project / ".codex/roles/other.config.toml").exists()


@pytest.mark.parametrize(
    "target", [".agents", ".codex/roles/bin", ".codex/environments/environment.toml"]
)
def test_reject_redirects_before_writing(install, tmp_path, target):
    project = tmp_path / "test project"
    link = project / target
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(tmp_path / "unrelated")
    install("--scope", "project", "--project", project, "--apply", expected=1)
    assert link.is_symlink() and not (tmp_path / "unrelated").exists()
    assert not (project / ".codex/roles/architect.config.toml").exists()


def test_personal_action_git_exclusion(install, tmp_path):
    project = tmp_path / "test project"
    subprocess.run(["git", "init", "-q", project], check=True)
    install("--scope", "user", "--project", project, "--apply")
    assert (project / ENV).is_file()
    assert not subprocess.check_output(["git", "status", "--porcelain"], cwd=project)


@pytest.mark.parametrize(
    "extra",
    [
        ("--name", "../other"),
        ("--name", "agent-role-setup", "--prompt", SKILL / "assets/architect.md"),
        ("--name", "agent-role-launch", "--prompt", SKILL / "assets/architect.md"),
        ("--name", "other"),
        ("--scope", "custom"),
        ("--environment", "../out.toml"),
        ("--scope", "project", "--skills-dir", "/tmp/elsewhere"),
    ],
)
def test_invalid_combinations(install, tmp_path, extra):
    install(
        "--scope",
        "project",
        "--project",
        tmp_path / "test project",
        "--apply",
        *extra,
        expected=2,
    )
    assert not list((tmp_path / "test project").iterdir())


def test_native_profile_preserves_personal_read_only(install, tmp_path):
    home = tmp_path / "custom home"
    home.mkdir()
    (home / "config.toml").write_text('sandbox_mode = "read-only"\n')
    options = ["--scope", "user", "--no-action", "--apply"]
    install(*options, expected=1)
    assert not (home / "architect.config.toml").exists()
    install(*options, "--sandbox", "read-only")
    assert (
        tomllib.loads((home / "architect.config.toml").read_text())["sandbox_mode"]
        == "read-only"
    )


@pytest.mark.parametrize("slug", ["teacher", "researcher", "challenger", "experimenter"])
def test_personal_builtin_profile_and_launch_skill(install, tmp_path, slug):
    args = ("--target", "codex", "--scope", "user", "--no-action")
    home = tmp_path / "custom home"
    skills = tmp_path / ".agents/skills"
    install(*args, "--builtin", slug)
    assert not home.exists() and not skills.exists()
    install(*args, "--builtin", slug, "--apply")
    install(*args, "--name", slug, "--status")
    config = tomllib.loads((home / f"{slug}.config.toml").read_text())
    assert config == {
        "model_instructions_file": f"prompts/{slug}.md",
        "sandbox_mode": "workspace-write",
    }
    assert (home / f"prompts/{slug}.md").read_bytes() == builtin_prompt(slug)
    skill = (skills / slug / "SKILL.md").read_text()
    assert yaml.safe_load(skill.split("---\n")[1])["name"] == slug
    assert f'bin/codex-{slug}" --title={slug.title()}' in skill
    assert "Ctrl+Shift+P" in skill
    assert f"Run: {slug.title()}" in skill
    assert "agent-role-setup" in skill
    assert 'test -n "${CODEX_THREAD_ID:-}" && python3 -I ' in skill
    assert (home / f"bin/codex-{slug}").is_file()
    assert not (home / "architect.config.toml").exists()
    assert not (home / "config.toml").exists()
    install(*args, "--apply")
    install(*args, "--builtin", slug, "--status")
    install(*args, "--status")


@pytest.mark.parametrize("slug", ["researcher", "challenger", "experimenter"])
def test_builtin_joins_existing_desktop_actions(install, tmp_path, slug):
    project = tmp_path / "test project"
    options = ("--scope", "project", "--project", project)
    install(*options, "--apply")
    install(*options, "--builtin", "teacher", "--extend", "--apply")
    original = tomllib.loads((project / ENV).read_text())["actions"]
    role = (*options, "--builtin", slug, "--sandbox", "read-only")
    install(*role, "--apply", expected=1)
    install(*role, "--extend", "--apply")
    install(*role, "--status")
    actions = tomllib.loads((project / ENV).read_text())["actions"]
    assert actions[:-1] == original
    assert [a["name"] for a in actions] == ["Architect", "Teacher", slug.title()]
    assert actions[-1]["command"] == (
        f"python3 -I .codex/roles/bin/codex-{slug} --title={slug.title()}"
    )
    profile = project / f".codex/roles/{slug}.config.toml"
    assert tomllib.loads(profile.read_text()) == {
        "model_instructions_file": f"prompts/{slug}.md",
        "sandbox_mode": "read-only",
    }


@pytest.mark.parametrize("slug", ["architect", *SPECIALISTS])
def test_custom_role_matching_builtin_can_add_action(install, tmp_path, slug):
    project = tmp_path / "test project"
    source = tmp_path / "custom.md"
    source.write_bytes(b"Personal instructions.\n")
    custom = ("--name", slug, "--prompt", source)
    install("--scope", "user", "--no-action", *custom, "--apply")
    prompt = tmp_path / f"custom home/prompts/{slug}.md"
    before = prompt.stat().st_mtime_ns
    options = ("--scope", "user", "--project", project)
    for flag in ("--builtin", "--name"):
        result = install(*options, flag, slug, "--apply", expected=1)
        assert str(prompt) in result.stderr
        assert not list(project.iterdir())
    install(*options, *custom, "--apply")
    variant = ("--builtin", slug, "--name", "alternate", "--title", "Alternate Role")
    install(*options, *variant, "--extend", "--apply")
    install(*options, *custom, "--status")
    install(*options, *variant, "--status")
    actions = tomllib.loads((project / ENV).read_text())["actions"]
    assert [a["name"] for a in actions] == [slug.title(), "Alternate Role"]
    assert prompt.read_bytes() == source.read_bytes()
    assert prompt.stat().st_mtime_ns == before
    assert prompt.with_name("alternate.md").read_bytes() == builtin_prompt(slug)


@pytest.mark.parametrize("custom", [False, True])
def test_missing_launcher_requires_original_source_even_for_identical_text(
    install, tmp_path, custom
):
    source = tmp_path / "private-instructions.md"
    source.write_bytes(builtin_prompt("researcher"))
    named = ("--scope", "user", "--name", "researcher")
    builtin_args = named
    custom_args = (*named, "--prompt", source)
    original, other = (custom_args, builtin_args) if custom else (builtin_args, custom_args)
    install(*original, "--no-action", "--apply")
    shortcut = tmp_path / ".agents/skills/researcher/SKILL.md"
    assert source.name not in shortcut.read_text()
    assert ("--prompt FILE" if custom else "--builtin researcher") in shortcut.read_text()
    launcher = tmp_path / "custom home/bin/codex-researcher"
    expected = launcher.read_bytes()
    launcher.unlink()
    project = tmp_path / "test project"
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    install(*other, "--no-action", "--status", expected=1)
    result = install(*other, "--project", project, "--apply", expected=1)
    assert str(shortcut) in result.stderr
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before
    assert not list(project.iterdir())
    install(*original, "--no-action", "--apply")
    install(*original, "--no-action", "--status")
    assert launcher.read_bytes() == expected


@pytest.mark.parametrize("role", ["architect", "researcher", "custom"])
def test_pre_effort_launcher_repair_keeps_original_delivery(install, tmp_path, role):
    home = tmp_path / "custom home"
    args = ("--scope", "user", "--name", "variant", "--no-action")
    if role == "custom":
        source = tmp_path / "custom.md"
        source.write_text("Custom instructions")
        args += ("--prompt", source)
    else:
        args += ("--builtin", role)
    install(*args, "--apply")
    launcher = home / "bin/codex-variant"
    prompt = home / "prompts/variant.md"
    if role == "architect":
        prompt.write_bytes((FIXTURES / "role-prompts/architect-d0e0777.txt").read_bytes())
    good, bad = PRE_EFFORT_RETAINED, PRE_EFFORT_BASE
    if role == "custom":
        good, bad = bad, good
    launcher.write_bytes(good)
    before = prompt.read_bytes(), launcher.stat().st_mtime_ns
    install(*args, "--status")
    install(*args, "--apply")
    assert (prompt.read_bytes(), launcher.stat().st_mtime_ns) == before
    assert launcher.read_bytes() == good
    launcher.write_bytes(bad)
    install(*args, "--apply", expected=1)
    assert launcher.read_bytes() == bad


@pytest.mark.parametrize("name", ["architect", "teacher"])
def test_previous_custom_base_is_not_switched_by_name_or_text(install, tmp_path, name):
    source = tmp_path / "custom.md"
    source.write_bytes(builtin_prompt(name))
    named = ("--scope", "user", "--name", name)
    args = (*named, "--prompt", source)
    install(*args, "--no-action", "--apply")
    shortcut = tmp_path / f".agents/skills/{name}/SKILL.md"
    unmarked = (FIXTURES / f"role-shortcuts/{name}-f5acba2.txt").read_bytes()
    shortcut.write_bytes(unmarked)
    launcher = tmp_path / f"custom home/bin/codex-{name}"
    launcher.write_bytes(F5_BASE.read_bytes())
    project = tmp_path / "test project"
    install(*named, "--no-action", "--status", expected=1)
    install(*named, "--project", project, "--apply", expected=1)
    assert not list(project.iterdir())
    install(*args, "--project", project, "--apply")
    install(*args, "--project", project, "--status")
    assert launcher.read_bytes() == F5_BASE.read_bytes()
    launcher.unlink()
    install(*args, "--project", project, "--apply")
    install(*args, "--project", project, "--status")
    assert b"RETAIN_ROLE = False\n" in launcher.read_bytes()
    assert shortcut.read_bytes() == unmarked
    launcher.write_bytes(F5_RETAINED.read_bytes())
    install(*args, "--project", project, "--status", expected=1)
    install(*args, "--project", project, "--apply", expected=1)
    assert launcher.read_bytes() == F5_RETAINED.read_bytes()


def test_existing_personal_teacher_reused_without_rewriting_files(install, tmp_path):
    args = ("--scope", "user", "--builtin", "teacher")
    home = tmp_path / "custom home"
    skill = tmp_path / ".agents/skills/teacher/SKILL.md"
    install(*args, "--no-action", "--apply")
    skill.write_bytes(LEGACY_TEACHER_SKILL)
    personal = [
        p for root in (home, skill.parent) for p in root.rglob("*") if p.is_file()
    ]
    before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in personal}
    install(*args, "--no-action", "--apply")
    install(*args, "--no-action", "--status")

    project = tmp_path / "new project"
    project.mkdir()
    install(*args, "--project", project, "--apply")
    install(*args, "--project", project, "--status")
    assert {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in personal} == before
    assert tomllib.loads((project / ENV).read_text())["actions"] == [
        {
            "name": "Teacher",
            "icon": "tool",
            "platform": "linux",
            "command": 'python3 -I "${CODEX_HOME:-$HOME/.codex}/bin/codex-teacher" --title=Teacher',
        }
    ]
    assert not (project / ".agents").exists()
    assert not (project / ".codex/roles").exists()


@pytest.mark.parametrize("legacy", [False, True])
def test_edited_personal_teacher_skill_is_not_reused(install, tmp_path, legacy):
    args = ("--scope", "user", "--builtin", "teacher")
    install(*args, "--no-action", "--apply")
    skill = tmp_path / ".agents/skills/teacher/SKILL.md"
    content = LEGACY_TEACHER_SKILL if legacy else skill.read_bytes()
    edited = content + b"\nPersonal customization.\n"
    skill.write_bytes(edited)
    project = tmp_path / "test project"
    install(*args, "--project", project, "--apply", expected=1)
    assert skill.read_bytes() == edited
    assert not list(project.iterdir())


@pytest.mark.parametrize(
    "role, revision",
    [
        ("architect", "1864a8c"),
        ("architect", "d9f645a"),
        ("architect", "7f2f28e"),
        ("architect", "f7c8d31"),
        ("architect", "1414cd1"),
        *((role, "f5acba2") for role in ("architect", *SPECIALISTS)),
        ("challenger", "7f2f28e"),
        ("researcher", "7f2f28e"),
        ("teacher", "7f2f28e"),
    ],
)
def test_add_action_preserves_previous_prompt_and_exact_extras(
    install, tmp_path, role, revision
):
    extra = tmp_path / "extra.md"
    extra.write_bytes(b"Project guidance.\n")
    first = tmp_path / "first.md"
    first.write_bytes(b"Client guidance.\r\n")
    named = ("--scope", "user", "--name", "variant")
    base = (*named, "--builtin", role)
    ordered = ("--extra-prompt", first, "--extra-prompt", extra)
    args = (*base, *ordered)
    install(*args, "--no-action", "--apply")
    prompt = tmp_path / "custom home/prompts/variant.md"
    current = prompt.read_bytes()
    launcher = tmp_path / "custom home/bin/codex-variant"
    launcher.write_bytes(snapshot_launcher(role, revision).read_bytes())
    launcher_before = launcher.read_bytes(), launcher.stat().st_mtime_ns
    fixture = FIXTURES / f"role-prompts/{role}-{revision}.txt"
    previous = b"\n\n".join([fixture.read_bytes(), first.read_bytes(), extra.read_bytes()])
    project = tmp_path / "test project"
    options = (*args, "--project", project)
    prompt.write_bytes(b"!" + previous[1:])
    install(*options, "--apply", expected=1)
    assert not list(project.iterdir())
    prompt.write_bytes(previous)
    before = prompt.stat().st_mtime_ns
    other = "teacher" if role == "architect" else "architect"
    install(*named, "--builtin", other, *ordered, "--project", project, "--apply", expected=1)
    assert not list(project.iterdir())
    for extras in (
        (),
        ("--extra-prompt", first),
        ("--extra-prompt", extra, "--extra-prompt", first),
    ):
        install(*base, *extras, "--project", project, "--apply", expected=1)
        assert not list(project.iterdir())
    extra.write_bytes(b"Changed guidance.\n")
    install(*options, "--apply", expected=1)
    assert not list(project.iterdir())
    extra.write_bytes(b"Project guidance.\n")
    result = install(*options, "--apply")
    if previous != current:
        assert "preserve previous prompt" in result.stdout
    install(*options, "--status")
    assert (prompt.read_bytes(), prompt.stat().st_mtime_ns) == (previous, before)
    assert (launcher.read_bytes(), launcher.stat().st_mtime_ns) == launcher_before
    prompt.write_bytes(b"!" + previous[1:])
    install(*options, "--status", expected=1)


@pytest.mark.parametrize(
    "role,revision",
    [
        ("architect", "07847f8"),
        ("teacher", "50a9d98"),
        ("architect", "7f2f28e"),
        ("architect", "1414cd1"),
        *((role, "f5acba2") for role in ("architect", *SPECIALISTS)),
        ("challenger", "7f2f28e"),
        ("researcher", "7f2f28e"),
        ("teacher", "7f2f28e"),
    ],
)
def test_add_action_preserves_unextended_snapshot(install, tmp_path, role, revision):
    args = ("--scope", "user", "--name", role)
    install(*args, "--no-action", "--apply")
    prompt = tmp_path / f"custom home/prompts/{role}.md"
    fixture = FIXTURES / f"role-prompts/{role}-{revision}.txt"
    prompt.write_bytes(fixture.read_bytes())
    launcher = tmp_path / f"custom home/bin/codex-{role}"
    launcher.write_bytes(snapshot_launcher(role, revision).read_bytes())
    shortcut = tmp_path / f".agents/skills/{role}/SKILL.md"
    if role in ("architect", "teacher"):
        unmarked = FIXTURES / f"role-shortcuts/{role}-f5acba2.txt"
        shortcut.write_bytes(unmarked.read_bytes())
    if revision in ("07847f8", "50a9d98"):
        install(*args, "--no-action", "--status", expected=1)
        legacy = FIXTURES / f"role-shortcuts/{role}-{revision}.txt"
        shortcut.write_bytes(legacy.read_bytes())
    files = (prompt, launcher, shortcut, tmp_path / f"custom home/{role}.config.toml")
    before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in files}
    project = tmp_path / "test project"
    options = (*args, "--project", project)
    install(*options, "--apply")
    install(*options, "--status")
    assert {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in files} == before
    action, = tomllib.loads((project / ENV).read_text())["actions"]
    assert action["name"] == role.title()
    assert action["command"] in shortcut.read_text()


@pytest.mark.parametrize(
    "role,revision,launcher_kind",
    [
        ("architect", "f7c8d31", "missing"),
        ("architect", "f7c8d31", "current"),
        ("architect", "f7c8d31", "f5-retained"),
        ("architect", "f7c8d31", "f5-base"),
        ("architect", "1414cd1", "base"),
        ("architect", "f5acba2", "base"),
        ("architect", "fdb582f", "base"),
        *((role, revision, "base") for role, revision in RETAINED_74DE249),
        ("architect", "current", "base"),
        ("architect", "missing", "base"),
        ("teacher", "7f2f28e", "current"),
        ("teacher", "current", "base"),
        ("teacher", "current", "f5-retained"),
        ("teacher", "missing", "missing"),
        *(
            (role, revision, launcher)
            for role in SPECIALISTS
            for revision, launcher in (
                ("f5acba2", "missing"),
                ("f5acba2", "current"),
                ("f5acba2", "f5-retained"),
                ("current", "f5-base"),
                ("missing", "f5-base"),
            )
        ),
    ],
)
def test_builtin_rejects_mixed_or_ambiguous_delivery_before_writes(
    install, tmp_path, role, revision, launcher_kind
):
    args = ("--scope", "user", "--builtin", role, "--name", "design")
    install(*args, "--no-action", "--apply")
    home = tmp_path / "custom home"
    prompt = home / "prompts/design.md"
    launcher = home / "bin/codex-design"
    if revision == "missing":
        prompt.unlink()
    elif revision != "current":
        fixture = FIXTURES / f"role-prompts/{role}-{revision}.txt"
        prompt.write_bytes(fixture.read_bytes())
    if launcher_kind == "missing":
        launcher.unlink()
    elif launcher_kind != "current":
        versions = {"base": BASE_LAUNCHER, "f5-base": F5_BASE, "f5-retained": F5_RETAINED}
        launcher.write_bytes(versions[launcher_kind].read_bytes())

    def snapshot():
        return {
            p: (p.read_bytes(), p.stat().st_mtime_ns)
            for p in tmp_path.rglob("*")
            if p.is_file()
        }

    project = tmp_path / "test project"
    before = snapshot()
    for options in (
        ("--no-action", "--status"),
        ("--project", project),
        ("--project", project, "--apply"),
    ):
        result = install(*args, *options, expected=1)
        assert "launcher" in result.stderr or str(launcher) in result.stderr
        assert snapshot() == before
        assert not list(project.iterdir())


@pytest.mark.parametrize(
    "role,revision",
    [
        ("architect", "1414cd1"),
        ("architect", "f5acba2"),
        ("architect", "d0e0777"),
        ("architect", "fdb582f"),
        *RETAINED_74DE249,
        *((role, "current") for role in ("architect", *SPECIALISTS)),
    ],
)
def test_repair_missing_retained_launcher_preserves_prompt(install, tmp_path, role, revision):
    args = ("--scope", "user", "--no-action", "--builtin", role)
    install(*args, "--apply")
    home = tmp_path / "custom home"
    prompt = home / f"prompts/{role}.md"
    if revision != "current":
        fixture = FIXTURES / f"role-prompts/{role}-{revision}.txt"
        prompt.write_bytes(fixture.read_bytes())
    before = prompt.read_bytes(), prompt.stat().st_mtime_ns
    launcher = home / f"bin/codex-{role}"
    expected = launcher.read_bytes()
    assert b"RETAIN_ROLE = True\n" in expected
    launcher.unlink()
    install(*args, "--status", expected=1)
    install(*args, "--apply")
    install(*args, "--status")
    assert launcher.read_bytes() == expected
    assert (prompt.read_bytes(), prompt.stat().st_mtime_ns) == before


@pytest.mark.parametrize("role,revision", [("architect", "fdb582f"), *RETAINED_74DE249])
def test_repair_retained_role_requires_exact_snapshot_and_extras(
    install, tmp_path, role, revision
):
    args = ("--scope", "user", "--no-action", "--builtin", role, "--name", "design")
    first, second = tmp_path / "first.md", tmp_path / "second.md"
    first.write_bytes(b"First.\r\n")
    second.write_bytes(b"Second.\n")
    extras = ("--extra-prompt", first, "--extra-prompt", second)
    install(*args, *extras, "--apply")
    home = tmp_path / "custom home"
    prompt = home / "prompts/design.md"
    launcher = home / "bin/codex-design"
    expected = launcher.read_bytes()
    old = (FIXTURES / f"role-prompts/{role}-{revision}.txt").read_bytes()
    snapshot = b"\n\n".join([old, first.read_bytes(), second.read_bytes()])
    assert prompt.read_bytes() != snapshot
    prompt.write_bytes(snapshot)
    install(*args, *extras, "--status")
    launcher.unlink()
    for content, options in (
        (b"!" + snapshot[1:], extras),
        (snapshot[:-1] + b"!", extras),
        (snapshot, ()),
        (snapshot, ("--extra-prompt", second, "--extra-prompt", first)),
    ):
        prompt.write_bytes(content)
        install(*args, *options, "--apply", expected=1)
        assert not launcher.exists()
        assert prompt.read_bytes() == content

    prompt.write_bytes(snapshot)
    before = prompt.stat().st_mtime_ns
    install(*args, *extras, "--apply")
    install(*args, *extras, "--status")
    assert launcher.read_bytes() == expected
    assert (prompt.read_bytes(), prompt.stat().st_mtime_ns) == (snapshot, before)


@pytest.mark.parametrize("change", ["missing-shortcut", "title", "engine", "edited-launcher"])
def test_previous_specialist_pair_requires_exact_files_and_command(
    install, tmp_path, change
):
    args = ("--scope", "user", "--builtin", "researcher", "--name", "architect")
    install(*args, "--no-action", "--apply")
    home = tmp_path / "custom home"
    prompt = home / "prompts/architect.md"
    prompt.write_bytes((FIXTURES / "role-prompts/researcher-f5acba2.txt").read_bytes())
    launcher = home / "bin/codex-architect"
    launcher.write_bytes(F5_BASE.read_bytes())
    shortcut = tmp_path / ".agents/skills/architect/SKILL.md"
    install(*args, "--no-action", "--status")
    if change == "missing-shortcut":
        shortcut.unlink()
    elif change == "edited-launcher":
        launcher.write_bytes(launcher.read_bytes() + b"# Custom\n")
    elif change == "title":
        args += ("--title", "Other")
    else:
        args += ("--engine", "/other/engine")
    project = tmp_path / "test project"
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    install(*args, "--no-action", "--status", expected=1)
    install(*args, "--project", project, "--apply", expected=1)
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before
    assert not list(project.iterdir())


@pytest.mark.parametrize("snapshot", ["architect-07847f8", "teacher-50a9d98"])
def test_add_action_preserves_previous_shortcut(install, tmp_path, snapshot):
    slug = snapshot.split("-")[0]
    args = ("--scope", "user", "--builtin", slug)
    install(*args, "--no-action", "--apply")
    skill = tmp_path / ".agents/skills" / slug / "SKILL.md"
    fixture = Path(__file__).parent / "fixtures/role-shortcuts" / f"{snapshot}.txt"
    skill.write_bytes(fixture.read_bytes())
    before = skill.stat().st_mtime_ns
    project = tmp_path / "test project"
    options = (*args, "--project", project)
    install(*options)
    assert not list(project.iterdir())
    result = install(*options, "--apply")
    assert "Ctrl+Shift+P" in result.stdout and f"Run: {slug.title()}" in result.stdout
    install(*options, "--status")
    assert skill.read_bytes() == fixture.read_bytes()
    assert skill.stat().st_mtime_ns == before
    action, = tomllib.loads((project / ENV).read_text())["actions"]
    assert action["command"] in skill.read_text()
    skill.write_bytes(skill.read_bytes().rstrip())
    install(*options, "--status", expected=1)


@pytest.mark.parametrize("component", ["prompt", "launcher", "linked-skill", "title", "engine"])
def test_manual_shortcut_does_not_bypass_conflicts(install, tmp_path, component):
    args = ("--scope", "user", "--builtin", "teacher")
    install(*args, "--no-action", "--apply")
    skill = tmp_path / ".agents/skills/teacher/SKILL.md"
    skill.write_bytes(LEGACY_TEACHER_SKILL)
    home = tmp_path / "custom home"
    if component == "linked-skill":
        source = skill.rename(tmp_path / "managed")
        skill.symlink_to(source)
    elif component == "title":
        args += ("--title", "My Teacher")
    elif component == "engine":
        args += ("--engine", "/different/engine")
    else:
        target = home / ("prompts/teacher.md" if component == "prompt" else "bin/codex-teacher")
        target.write_bytes(target.read_bytes() + b"\n")
    project = tmp_path / "test project"
    install(*args, "--project", project, "--apply", expected=1)
    assert skill.read_bytes() == LEGACY_TEACHER_SKILL
    assert not list(project.iterdir())


@pytest.mark.parametrize(
    "target, destination",
    [
        ("codex", ".codex/roles/prompts/architect.md"),
        ("claude-code", ".claude/roles/architect.md"),
        ("antigravity", ".agents/agents/architect.md"),
        ("gemini-cli", ".gemini/roles/architect.md"),
    ],
)
@pytest.mark.parametrize("include_delegation", [False, True])
def test_custom_architect_uses_only_selected_files(
    install, tmp_path, target, destination, include_delegation
):
    project = tmp_path / "test project"
    prompt = SKILL / "assets/challenger.md"
    args = [
        "--target", target, "--scope", "project", "--project", project,
        "--name", "architect", "--prompt", prompt,
    ]
    expected = prompt.read_bytes()
    if include_delegation:
        rules = SKILL / "assets/delegation.md"
        args.extend(["--extra-prompt", rules])
        expected += b"\n\n" + rules.read_bytes()
    install(*args, "--apply")
    install(*args, "--status")
    body = (project / destination).read_bytes()
    if target == "antigravity":
        body = body.split(b"---\n", 2)[2]
    assert body == expected


def test_primary_roles_coexist_with_guarded_codex_skill(install, tmp_path):
    project = tmp_path / "test project"
    options = ("--scope", "project", "--project", project)
    install(*options, "--apply")
    install("--target", "codex", *options, "--status")
    for client in ("claude-code", "antigravity", "gemini-cli"):
        install("--target", client, *options, "--apply")
    install(*options, "--status")
    source = builtin_prompt("architect")
    assert (project / ".codex/roles/prompts/architect.md").read_bytes() == source
    assert (project / ".claude/roles/architect.md").read_bytes() == b"\n\n".join(
        [source, (SKILL / "assets/clients/claude-code.md").read_bytes()]
    )
    assert (project / ".gemini/roles/architect.md").read_bytes() == b"\n\n".join(
        [source, (SKILL / "assets/clients/gemini-cli.md").read_bytes()]
    )
    agent = (project / ".agents/agents/architect.md").read_bytes()
    assert agent.split(b"---\n", 2)[2] == b"\n\n".join(
        [source, (SKILL / "assets/clients/antigravity.md").read_bytes()]
    )

    skill = (project / ".agents/skills/architect/SKILL.md").read_text()
    script = skill.split("```sh\n")[1].split("\n```")[0]
    # Exercise the generated command with a stub, without calling the launcher.
    stub = tmp_path / "python3"
    stub.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > called\n')
    stub.chmod(0o700)
    env = {"PATH": str(tmp_path)}
    result = subprocess.run(["/bin/sh", "-c", script], cwd=project, env=env)
    assert result.returncode != 0 and not (project / "called").exists()
    env["CODEX_THREAD_ID"] = "test"
    subprocess.run(["/bin/sh", "-c", script], cwd=project, env=env, check=True)
    assert (project / "called").read_text().splitlines() == [
        "-I",
        ".codex/roles/bin/codex-architect",
        "--title=Architect",
    ]


@pytest.mark.parametrize(
    "relative",
    [
        ".agents/agents/architect/agent.md",
        ".agents/agents/different.md",
        ".agent/agents/other/agent.md",
        "../.agents/agents/architect.md",
        "../.gemini/config/agents/architect.md",
        "../.gemini/config/agents/architect/agent.md",
    ],
)
def test_antigravity_conflict_before_project_write(install, tmp_path, relative):
    project = tmp_path / "test project"
    (tmp_path / ".git").mkdir()
    existing = project / relative
    existing.parent.mkdir(parents=True)
    content = b'---\r\nname: "architect" # Existing\r\n---\r\nPreserve'
    existing.write_bytes(content)
    result = install(
        "--target",
        "antigravity",
        "--scope",
        "project",
        "--project",
        project,
        "--apply",
        expected=1,
    )
    assert "Conflicting agent" in result.stderr
    assert existing.read_bytes() == content
    assert not (project / ".agents/agents/architect.md").exists()


def test_antigravity_user_conflict_and_distinct_slug(install, tmp_path):
    folder = tmp_path / ".gemini/config/agents"
    existing = folder / "architect/agent.md"
    existing.parent.mkdir(parents=True)
    existing.write_text("Local")
    options = ("--target", "antigravity", "--scope", "user", "--apply")
    install(*options, expected=1)
    assert not (folder / "architect.md").exists()
    install(*options, "--name", "on", "--prompt", SKILL / "assets/architect.md")
    metadata = (folder / "on.md").read_text().split("---\n", 2)[1]
    assert yaml.safe_load(metadata)["name"] == "on"
    assert existing.read_text() == "Local"


@pytest.mark.parametrize("data", [b"\xff", b"\xef\xbb\xbf  ", b"x\x00y"])
def test_invalid_prompt_never_installed(install, tmp_path, data):
    prompt = tmp_path / "bad.md"
    prompt.write_bytes(data)
    project = tmp_path / "test project"
    install(
        "--target",
        "claude-code",
        "--scope",
        "project",
        "--project",
        project,
        "--prompt",
        prompt,
        "--apply",
        expected=1,
    )
    assert not list(project.iterdir())


@pytest.mark.parametrize(
    "target", ["codex", "claude-code", "antigravity", "gemini-cli"]
)
@pytest.mark.parametrize("data", [None, b"\xff", b"  ", b"x\x00y"])
def test_bad_extra_rejected_before_writes(install, tmp_path, target, data):
    extra = tmp_path / "extra.md"
    if data is not None:
        extra.write_bytes(data)
    install(
        "--target",
        target,
        "--scope",
        "project",
        "--project",
        tmp_path / "test project",
        "--extra-prompt",
        extra,
        "--apply",
        expected=1,
    )
    assert not list((tmp_path / "test project").iterdir())
    assert not (tmp_path / "custom home").exists()


@pytest.mark.parametrize(
    "target", ["codex", "claude-code", "antigravity", "gemini-cli"]
)
def test_builtin_and_custom_prompt_mutually_exclusive(install, tmp_path, target):
    install(
        "--target",
        target,
        "--scope",
        "project",
        "--project",
        tmp_path / "test project",
        "--builtin",
        "architect",
        "--prompt",
        SKILL / "assets/architect.md",
        "--apply",
        expected=2,
    )
    assert not list((tmp_path / "test project").iterdir())


@pytest.mark.parametrize(
    "builtin, name",
    [
        (None, "architect-custom"),
        (None, "architect"),
        ("architect", "architect-custom"),
        ("challenger", "architect"),
        ("experimenter", "architect-custom"),
    ],
)
def test_codex_named_role_composes_only_explicit_extras(install, tmp_path, builtin, name):
    project = tmp_path / "test project"
    prompt = tmp_path / "custom.md"
    prompt.write_bytes(b"Custom instructions\r\n")
    (tmp_path / "codex.md").write_bytes(b"Not implicit")
    extras = [tmp_path / "first.md", tmp_path / "second.md"]
    for path, content in zip(extras, [b"First\r\n", b"Second\n"]):
        path.write_bytes(content)
    args = ["--scope", "project", "--project", project, "--name", name]
    args += ["--builtin", builtin] if builtin else ["--prompt", prompt]
    for extra in extras:
        args += ["--extra-prompt", extra]
    install(*args, "--apply")
    base = project / ".codex/roles"
    config = tomllib.loads((base / f"{name}.config.toml").read_text())
    assert "model" not in config
    source = builtin_prompt(builtin) if builtin else prompt.read_bytes()
    dest = base / config["model_instructions_file"]
    assert dest.read_bytes() == b"\n\n".join(
        [source, *[p.read_bytes() for p in extras]]
    )
    before = dest.read_bytes(), dest.stat().st_mtime_ns
    install(*args, "--apply")
    install(*args, "--status")
    assert (dest.read_bytes(), dest.stat().st_mtime_ns) == before
