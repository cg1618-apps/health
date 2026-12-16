# CI runs the full backend suite on every pull request

`media`, `food`, `travel` and `art` run a *selected* backend suite on a pull
request into `dev` (`scripts/pr_tests.py`) and the full one in the merge queue.
health runs the full suite on every run.

The selection exists because those suites take minutes and the merge queue
re-runs everything anyway. health's suite takes well under a minute, and almost
all of it is the harness and the contract — exactly the files a selection
script treats as "changes what every test means" and answers with the full
suite. A selection script here would be code to maintain that selects nothing.

The job keeps everything else the siblings' has: one job named `test`, the
documentation-only fast path, `merge_group` as a trigger, the executable-bit
check by `git ls-tree`, one Alembic head, ruff, shellcheck, and the frontend
lint, tests and build. It adds `ruff format --check .`: `media`'s `ruff.toml`
names it as the backend check, though no sibling's CI runs it, and a new
repository is the one moment it costs nothing to make true.

Revisit when a full run grows past a few minutes; `art`'s `scripts/pr_tests.py`
and its test are the ones to copy then.

Rejected:

- **Copying `scripts/pr_tests.py` now**, for uniformity — uniform machinery
  with no effect is the cost without the benefit.
