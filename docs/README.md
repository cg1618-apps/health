# Documentation for health

Start here. Every page describes the system **as it is**, in the present tense —
never how it got here. The record of how things changed lives in git history and
in `notes/`.

| Page | What it holds |
| --- | --- |
| `api.md` | Every endpoint: today, the health probe alone. |
| `data-model.md` | Every table and constraint. Today, none, and how the chain starts. |
| `deployment-selfhost.md` | What a release does to the box, the migration hook the platform calls, and what to do when a rollback freezes. |
| `frontend.md` | The frontend's layout and pages, and how the built bundle reaches a browser. |
| `logging.md` | What a log line looks like, and why an inbound `X-Request-ID` is validated though this app is gated. health's half of a platform contract. |
| `testing.md` | Which databases the tests build, how the hook and the migrations are tested, and what CI runs. |
| `to-do-next.md` | Decided work nobody has started, in build order. |
| `notes/decisions/` | Why things are the way they are, including rejected alternatives and deliberate divergences from `media`: one file per decision, `YYYY-MM-DD-<topic>.md`. The one place that is allowed to talk about the past. |

Pages appear as the application does. The skeleton itself — ports, commands,
migration rules — is documented in `CLAUDE.md`.
