"""Every model, re-exported so `from app import models` reaches all of them.

Empty: health has no tables yet. The module exists because `alembic/env.py`
and the migration tests import it for its side effect - registering every
table on `Base.metadata` - and a model missing from this file is a table
missing from the next migration, with nothing to say so.
"""

__all__: list[str] = []
