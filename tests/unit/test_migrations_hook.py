"""deploy/migrations, run - not read.

The platform calls this hook on the box, unattended, and a wrong answer misleads
a deploy or a rollback. So each subcommand is executed here against the real
script, with a stub standing in for `docker`: the quoting, the exit codes and
which commands it sends are all exercised without a container or a database.

**Every run is a copy of the hook in a sandbox under `tmp_path`**, never the
script in place. The hook `cd`s to its own app root and sources `.env` from
there when one exists; run in place on a development machine, that would load
the developer's real credentials into a test. In the sandbox there is no
`.env`, and what sits beside the hook is exactly what the test put there.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / "deploy" / "migrations"


def bash() -> str:
    """The bash that runs the hook. Windows has no /bin/bash on PATH."""
    candidates = [
        r"C:\Program Files\Git\bin\bash.exe",
        r"C:\Program Files (x86)\Git\bin\bash.exe",
        shutil.which("bash"),
    ]
    found = next((b for b in candidates if b and Path(b).exists()), None)
    return found or "bash"


def posix(path: Path) -> str:
    """A path as Git Bash reads it inside a script (C:/x, not C:\\x)."""
    return str(path).replace("\\", "/")


def write_executable(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8", newline="\n")
    path.chmod(0o755)


class Sandbox:
    """An app root holding a copy of the hook, and a `docker` stub on PATH.

    The stub writes every call it receives to `docker.log`, so a test can
    assert what was - and was not - asked of docker.
    """

    def __init__(self, root: Path):
        self.root = root
        self.app = root / "app"
        self.hook = self.app / "deploy" / "migrations"
        self.bin = root / "bin"
        self.log = root / "docker.log"
        self.hook.parent.mkdir(parents=True)
        shutil.copyfile(HOOK, self.hook)
        self.hook.chmod(0o755)

    def docker(self, body: str) -> None:
        write_executable(
            self.bin / "docker",
            "#!/usr/bin/env bash\n" f'echo "$*" >> "{posix(self.log)}"\n' + body,
        )

    def calls(self) -> list[str]:
        if not self.log.exists():
            return []
        return self.log.read_text(encoding="utf-8").splitlines()

    def run(self, *args: str) -> subprocess.CompletedProcess:
        env = {
            "PATH": f"{self.bin}{os.pathsep}{os.environ.get('PATH', '')}",
            "POSTGRES_USER": "health",
            "POSTGRES_DB": "health",
            "PLATFORM_DIR": str(self.root),
            "PYTHON": sys.executable,
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
            "HOME": str(self.root),
        }
        return subprocess.run(
            [bash(), str(self.hook), *args], capture_output=True, text=True, env=env
        )


@pytest.fixture
def sandbox(tmp_path) -> Sandbox:
    return Sandbox(tmp_path)


def test_it_fails_fast():
    assert "set -euo pipefail" in HOOK.read_text(encoding="utf-8")


def test_an_unknown_subcommand_exits_non_zero_and_says_so(sandbox):
    sandbox.docker("exit 1\n")
    result = sandbox.run("nonsense")
    assert result.returncode != 0, result.stdout
    assert "usage:" in result.stderr.lower(), result.stderr
    assert result.stdout.strip() == "", "usage belongs on stderr, not stdout"
    assert sandbox.calls() == []


# ---------------------------------------------------------------------------
# current
# ---------------------------------------------------------------------------


def stub_database(sandbox: Sandbox, version_table: str | None) -> None:
    """`version_table` is the contents of alembic_version: None for "the table
    does not exist", "" for "it exists and is empty", otherwise the revision."""
    exists = "f" if version_table is None else "t"
    rows = version_table or ""
    sandbox.docker(
        "# The SQL is the last argument of `... psql -U u -d d -tA -c <sql>`.\n"
        'sql="${!#}"\n'
        'case "${sql}" in\n'
        f'    *to_regclass*) echo "{exists}" ;;\n'
        f'    *alembic_version*) printf "%s\\n" "{rows}" ;;\n'
        '    *) echo "stub got unexpected SQL: ${sql}" >&2; exit 1 ;;\n'
        "esac\n"
    )


def test_current_answers_base_when_nothing_has_been_migrated(sandbox):
    # Every app's FIRST deploy runs against a database with no alembic_version
    # table, because nothing has created it yet. That is a state with a
    # correct answer, not an error: `base` is Alembic's own name for "before
    # the first revision". Erroring here refuses the deploy that would have
    # created the schema - which is how travel's first deploy failed.
    stub_database(sandbox, version_table=None)
    result = sandbox.run("current")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "base", result.stdout


def test_current_answers_base_when_the_table_exists_but_is_empty(sandbox):
    # `alembic downgrade base` leaves the table behind with no rows.
    stub_database(sandbox, version_table="")
    result = sandbox.run("current")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "base", result.stdout


def test_current_answers_the_revision_when_one_is_applied(sandbox):
    # The mirror of the two above: a hook hard-coded to print `base` would
    # pass both of them and reverse the whole schema on a rollback.
    stub_database(sandbox, version_table="0001_baseline")
    result = sandbox.run("current")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "0001_baseline", result.stdout


def test_current_reaches_the_shared_postgresql_through_the_platform(sandbox):
    stub_database(sandbox, version_table="0001_baseline")
    sandbox.run("current")
    calls = sandbox.calls()
    assert calls, "current asked docker nothing"
    expected = f"compose -f {sandbox.root}/docker-compose.prod.yml exec -T db psql"
    assert all(
        call.replace("\\", "/").startswith(expected.replace("\\", "/")) for call in calls
    ), calls


# ---------------------------------------------------------------------------
# added - from git alone, no database and no containers
# ---------------------------------------------------------------------------


def git(cwd: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


@pytest.fixture
def history(sandbox):
    """A repository with three commits: a baseline revision, a second one
    added, then the baseline deleted. Returns the three commit ids."""
    versions = sandbox.app / "alembic" / "versions"
    versions.mkdir(parents=True)
    git(sandbox.app, "init", "-q")
    (versions / "0001_baseline.py").write_text("revision = '0001'\n", encoding="utf-8")
    git(sandbox.app, "add", ".")
    git(sandbox.app, "commit", "-q", "-m", "one")
    first = git(sandbox.app, "rev-parse", "HEAD")
    (versions / "0002_second.py").write_text("revision = '0002'\n", encoding="utf-8")
    git(sandbox.app, "add", ".")
    git(sandbox.app, "commit", "-q", "-m", "two")
    second = git(sandbox.app, "rev-parse", "HEAD")
    git(sandbox.app, "rm", "-q", "alembic/versions/0001_baseline.py")
    git(sandbox.app, "commit", "-q", "-m", "three")
    third = git(sandbox.app, "rev-parse", "HEAD")
    # Any docker call at all is a failure: `added` is asked on a GitHub-hosted
    # runner, where there is no PostgreSQL and no compose project.
    sandbox.docker('echo "added must not call docker" >&2\nexit 97\n')
    return first, second, third


def test_added_lists_a_revision_a_deploy_would_add(sandbox, history):
    first, second, _ = history
    result = sandbox.run("added", first, second)
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["alembic/versions/0002_second.py"]
    assert sandbox.calls() == []


def test_added_prints_nothing_and_succeeds_when_nothing_is_added(sandbox, history):
    # Printing nothing and failing are opposite answers: the platform refuses
    # on a non-zero exit rather than reading it as "none".
    first, _, _ = history
    result = sandbox.run("added", first, first)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""
    assert sandbox.calls() == []


def test_added_ignores_a_deleted_revision_file(sandbox, history):
    # Plain `git diff --name-only` reports a deletion exactly like an
    # addition, and bin/rollback reads a non-empty answer as "this deploy
    # changed the schema" - observed on art after a rehearsal was cleaned up.
    _, second, third = history
    result = sandbox.run("added", second, third)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


# ---------------------------------------------------------------------------
# downgrade - refuses an irreversible revision, having reversed nothing
# ---------------------------------------------------------------------------


REVISION = '''"""{rev}"""

revision = "{rev}"
down_revision = {down!r}
branch_labels = None
depends_on = None
{marker}

def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
'''


@pytest.fixture
def chain(sandbox):
    """A chain a <- b <- c in the sandbox, with b declared irreversible.

    The marked revision is LOAD-BEARING: the repository's own chain holds
    nothing marked, so a refusal test against it would pass with the refusal
    deleted. Downgrading to b is the mirror - c, the only revision reversed,
    is not marked - and proves the refusal below comes from the marker.

    The stub runs the hook's Python check with this test's interpreter (which
    has Alembic) against the sandbox's alembic.ini, standing in for
    `docker compose run --entrypoint python app`, and records the real
    `alembic downgrade` call instead of running it.
    """
    (sandbox.app / "alembic.ini").write_text(
        "[alembic]\nscript_location = alembic\n", encoding="utf-8"
    )
    versions = sandbox.app / "alembic" / "versions"
    versions.mkdir(parents=True)
    for rev, down, marker in (("a", None, ""), ("b", "a", "irreversible = True\n"), ("c", "b", "")):
        (versions / f"{rev}.py").write_text(
            REVISION.format(rev=rev, down=down, marker=marker), encoding="utf-8"
        )
    sandbox.docker(
        'for arg; do last="$arg"; done\n'
        'case "$*" in\n'
        '    *"--entrypoint python"*) exec "$PYTHON" - "$last" ;;\n'
        '    *"--entrypoint alembic"*) exit 0 ;;\n'
        '    *) echo "stub got unexpected call: $*" >&2; exit 1 ;;\n'
        "esac\n"
    )
    return sandbox


def reversals(sandbox: Sandbox) -> list[str]:
    return [call for call in sandbox.calls() if "--entrypoint alembic" in call]


@pytest.mark.parametrize("target", ["a", "base"])
def test_downgrade_refuses_a_range_holding_an_irreversible_revision(chain, target):
    result = chain.run("downgrade", target)
    assert result.returncode != 0, result.stdout
    assert "irreversible" in result.stderr, result.stderr
    assert "b.py" in result.stderr, result.stderr
    # Refused BEFORE anything ran: a partial downgrade leaves a schema that
    # matches neither image.
    assert reversals(chain) == []


def test_downgrade_reverses_a_range_with_nothing_marked(chain):
    """The mirror: same chain, same stub, a target above the marked revision."""
    result = chain.run("downgrade", "b")
    assert result.returncode == 0, result.stderr
    assert len(reversals(chain)) == 1
    assert reversals(chain)[0].endswith("--entrypoint alembic app downgrade b")


def test_the_marker_is_the_exact_line(chain):
    """A comment mentioning the marker is not the marker."""
    revision = chain.app / "alembic" / "versions" / "b.py"
    revision.write_text(
        revision.read_text(encoding="utf-8").replace(
            "irreversible = True", "# irreversible = True is not set here"
        ),
        encoding="utf-8",
    )
    result = chain.run("downgrade", "a")
    assert result.returncode == 0, result.stderr
    assert len(reversals(chain)) == 1
