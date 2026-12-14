# The migration hook refuses an irreversible revision, as media's does

`deploy/migrations downgrade` checks every revision between the head and the
target for the line `irreversible = True` and refuses — non-zero, having
reversed nothing — when any carries it. The arm is `media`'s, copied.

This diverges from `travel` and `art`, whose skeleton health otherwise copies:
their hooks hand the target straight to Alembic, and meet the platform's
requirement only because no revision of theirs is marked. `art`'s own
deployment notes say so and name `media`'s marker as the convention to copy.

The platform requires the refusal (`docs/registry.md`, "the hook answers three
subcommands"), and it protects data rather than availability: the rollback runs
unattended on the box, and reversing a revision that removed something invents
a thing in its shape. For health data, which is entered by hand and cannot be
re-entered from memory, that is the worst kind of failure, so the refusal is in
place before the first revision that could need it rather than added on the day
one does.

The revisions are enumerated by Alembic (`iterate_revisions`), not by globbing
the directory or diffing git, because only Alembic knows the chain's shape: a
file not on the path from head to target is not being reversed and must not
veto the rollback.

Rejected:

- **Copying travel's and art's hook as it is** — vacuous compliance that turns
  into a defect with the first marked revision, and nothing would say so.
- **A marker of health's own** — `media`'s exact line is what the platform's
  documentation names, and one spelling across the box is one thing to grep.
