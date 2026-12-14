# API

Every endpoint is under `/api`. There is no authentication in this app:
Cloudflare Access gates the whole hostname, so reads and writes will share one
prefix. There are no tables yet ([data-model.md](data-model.md)), so the only
endpoint is the health probe.

## Conventions

- JSON in and out.
- **Errors are `{"detail": "<sentence>"}`**, FastAPI's shape; a
  request-validation 422 keeps FastAPI's default body, where `detail` is a
  list.
- An unknown path under `/api/` is a **404**, never the frontend's HTML: the
  SPA catch-all refuses the `api` prefix ([frontend.md](frontend.md)).
- Every response carries `X-Request-ID` ([logging.md](logging.md)).

## Health

| Method | Path | Returns |
| --- | --- | --- |
| GET | `/api/health` | `200 {"status": "ok"}` or `503 {"status": "unavailable"}` |

`200` only when all three hold: the database answers, the revision it is
stamped with (`alembic_version.version_num`) can be read, and that revision is
the one head the running code ships (`alembic/versions/`). Anything else is
`503` with the same body, including:

- the database unreachable, or never migrated (no `alembic_version` table);
- the table empty, which is what `alembic downgrade base` leaves;
- the database at a revision the code does not expect — the state a failed,
  half-rolled-back deploy leaves behind, while pages still serve;
- the revision files unreadable, or holding more than one head.

The path is the platform's `apps.yml` `health_path`; the deploy pipeline and
the container's healthcheck both probe it. The head the code expects is read
once per process and cached, since the image's files cannot change under it.
The body never says which condition failed: the path is public behind the
tunnel, and the answer is only whether the app can serve.
