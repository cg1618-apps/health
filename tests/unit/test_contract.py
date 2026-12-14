"""The platform's app contract, as far as this repository can see it.

The platform's `apps.yml` is the source of truth for this app's port, health
path, image name and database, and `bin/deploy`, `bin/health` and
`bin/rollback` act on it. That file lives in another repository, which CI here
does not check out - so its values are written down once, below, and every
file in this repository that restates one is pinned to them. A change to the
registry entry is a change here too; the test failing is the reminder.

What is not here: a running container, which is the rest of the contract, and
the executable bit on `deploy/migrations`, which CI asserts from the commit
with `git ls-tree` (a test reading the working tree could not tell).
"""

import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]

# The registry entry, cg1618-apps/platform apps.yml, `name: health`.
APP = "health"
PORT = 8004
VITE_PORT = 5173 + (PORT - 8000)  # the box-wide allocation
HEALTH_PATH = "/api/health"
DATABASE = "health"

# A filled-in value on any variable whose name says it holds a secret...
SECRET_ASSIGNMENT = re.compile(r"^([A-Z0-9_]*(?:PASSWORD|SECRET|TOKEN|KEY))=(.*)$")
# ...and a password inside a connection URL, which carries no such name.
URL_CREDENTIAL = re.compile(r"://[^\s:/@]+:([^\s@/]+)@")


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# .env.example and .gitignore
# ---------------------------------------------------------------------------


def test_the_env_example_declares_the_database_connection():
    # DATABASE_URL from the environment is part of the contract, and
    # .env.example is where a fresh machine learns it exists.
    text = read(".env.example")
    assert "DATABASE_URL=" in text
    assert "POSTGRES_PASSWORD=" in text
    assert f"POSTGRES_DB={DATABASE}" in text


def test_the_env_example_carries_no_filled_in_secret():
    # It is committed. A value here is a published credential.
    #
    # Every line is examined - commented ones included, since an example is
    # written as a comment - and a password inside a connection URL as well as
    # the right-hand side of an assignment.
    for raw in read(".env.example").splitlines():
        line = raw.lstrip("#").strip()

        assignment = SECRET_ASSIGNMENT.match(line)
        assert not (assignment and assignment.group(2)), raw

        assert URL_CREDENTIAL.search(line) is None, raw


def test_the_secret_detector_can_actually_fail():
    """The mirror. Without it a pattern that never matches passes above."""
    assignment = SECRET_ASSIGNMENT.match("POSTGRES_PASSWORD=hunter2")
    assert assignment and assignment.group(2)
    assert URL_CREDENTIAL.search("DATABASE_URL=postgresql://u:hunter2@db/health")


def test_the_env_example_leaves_database_url_unset():
    # Honoured verbatim, so a value here would override the password
    # bin/provision generates on the box and fail the first deploy with
    # `password authentication failed`.
    assert re.search(r"^DATABASE_URL=", read(".env.example"), re.MULTILINE) is None


def test_the_compose_project_name_is_pinned():
    # Compose derives it from the directory otherwise, and a different project
    # means a different volume - which looks exactly like data loss.
    assert f"COMPOSE_PROJECT_NAME={APP}" in read(".env.example")


def test_the_secrets_are_ignored():
    ignored = read(".gitignore").splitlines()
    for name in (".env", "credentials.json", "CLAUDE.local.md"):
        assert name in ignored, name


def test_the_secrets_stay_out_of_the_image():
    ignored = read(".dockerignore").splitlines()
    for name in (".env", "credentials.json"):
        assert name in ignored, name


# ---------------------------------------------------------------------------
# The registry's values, wherever this repository restates them
# ---------------------------------------------------------------------------


def test_the_compose_file_builds_the_image_the_scripts_tag():
    # bin/deploy tags the outgoing image `<app>-app:previous` and bin/rollback
    # swaps it back. Any other name prints "no current image" on every deploy
    # and freezes on every rollback.
    compose = yaml.safe_load(read("docker-compose.prod.yml"))
    assert compose["services"]["app"]["image"] == f"{APP}-app:local"
    assert compose["services"]["app"]["environment"]["PORT"] == PORT


def test_the_health_router_serves_the_registered_path():
    from app.routers import health

    assert health.router.prefix == HEALTH_PATH


def test_the_log_label_is_the_registry_name():
    from app.logging_config import APP_NAME

    assert APP_NAME == APP


def test_the_config_defaults_name_this_apps_database():
    from app.config import Settings

    settings = Settings(_env_file=None)
    assert settings.postgres_db == DATABASE


def test_vite_runs_on_this_apps_slot_and_refuses_to_move():
    config = read("frontend/vite.config.js")
    assert f"port: {VITE_PORT}," in config
    # Without strictPort a taken port silently moves to the next one, which
    # is another app's slot on a laptop running all of them.
    assert "strictPort: true" in config
    assert f"'/api': 'http://localhost:{PORT}'" in config


def test_dev_ps1_guards_this_apps_port_and_probes_its_health_path():
    script = read("dev.ps1")
    assert f"$backendPort = {PORT}" in script
    assert f"http://localhost:{VITE_PORT}/" in script
    assert f"$backendPort{HEALTH_PATH}" in script


# ---------------------------------------------------------------------------
# The workflows
# ---------------------------------------------------------------------------


def workflow(name: str) -> dict:
    # PyYAML reads the bare key `on` as the boolean True.
    data = yaml.safe_load(read(f".github/workflows/{name}"))
    data["on"] = data.pop(True, data.get("on"))
    return data


def test_the_deploy_workflow_calls_the_platforms_and_does_nothing_itself():
    deploy = workflow("deploy.yml")
    assert deploy["on"] == {"push": {"branches": ["main"]}}
    assert deploy["jobs"] == {
        "deploy": {
            "uses": "cg1618-apps/platform/.github/workflows/deploy-app.yml@main",
            "with": {"app": APP},
        }
    }


def test_no_pull_request_job_names_the_self_hosted_runner():
    # Every repository here is public and the runner is a machine in a house.
    # A fork's pull request reaching it is the standard catastrophe, and
    # nothing in the platform can see this repository's workflows to stop it.
    for name in ("ci.yml", "deploy.yml"):
        data = workflow(name)
        if "pull_request" not in data["on"] and "pull_request_target" not in data["on"]:
            continue
        for job in data["jobs"].values():
            assert job.get("runs-on") == "ubuntu-latest", (name, job.get("runs-on"))
    assert "pull_request" not in workflow("deploy.yml")["on"]


def test_ci_reports_the_required_check():
    # `test` is the check the rulesets require on main and dev. Renaming the
    # job leaves every pull request waiting for a check that never arrives.
    assert list(workflow("ci.yml")["jobs"]) == ["test"]


# ---------------------------------------------------------------------------
# Line endings
# ---------------------------------------------------------------------------


def test_shell_scripts_are_checked_out_with_lf():
    # A CR after the shebang fails on the box with "bad interpreter", and in
    # the Windows test suite, which runs the hook through Git Bash.
    attributes = read(".gitattributes").splitlines()
    assert "*.sh text eol=lf" in attributes
    assert "deploy/migrations text eol=lf" in attributes
    for path in ("deploy/migrations", "entrypoint.sh"):
        assert b"\r\n" not in (ROOT / path).read_bytes(), path


def test_the_frontend_lockfile_names_this_app():
    # A lockfile copied from a sibling and never reinstalled carries the
    # sibling's dependency set; `npm ci` then installs what package.json no
    # longer asks for.
    lock = json.loads(read("frontend/package-lock.json"))
    package = json.loads(read("frontend/package.json"))
    assert lock["packages"][""]["dependencies"] == package["dependencies"]
