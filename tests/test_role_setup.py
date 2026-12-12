"""Exercise the distributed setup skill from an unrelated working directory."""

import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

SKILL = Path(__file__).resolve().parents[1] / "skills/codex-role-setup"
ENV = Path(".codex/environments/environment.toml")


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
    assert (base / config["model_instructions_file"]).read_bytes() == (
        SKILL / "assets/architect.md"
    ).read_bytes()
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
