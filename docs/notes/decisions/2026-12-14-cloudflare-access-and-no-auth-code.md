# Cloudflare Access over the whole hostname, permanently, and no auth code in the app

health has one user and no accounts. Cloudflare Access authenticates every
request before it reaches the box, so the app has no login page, no session,
no password and no route guard, and reads and writes share one prefix.

**Unlike `travel` and `art`, this is not expected to change.** Health data is
on the platform's never-public list (`bin/validate_apps.py`, `NEVER_PUBLIC`):
the registry refuses `exposure: public` for this app. So nothing here is built
for a future flip — no `/s/...` share prefix, no `visibility` column, no share
tokens. Those exist in `art` because publishing is a change that app is meant
to want; here they would be machinery for a change the platform forbids.

The inbound `X-Request-ID` is still validated as every app validates it
(`docs/logging.md`): the edge gate is the platform's guarantee, and validating
what passes it is still this app's.

Rejected:

- **An app-level password**, for the same reasons `travel` and `art` rejected
  one: a second gate behind Access protects nothing Access does not, and is one
  more credential to keep.
- **Building visibility now, in case.** A guard that has to be deleted to
  allow an intended change is a speed bump; one for a change that is refused
  outright is dead code.
