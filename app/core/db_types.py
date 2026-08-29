from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB

# JSONB on Postgres (production), plain JSON everywhere else (e.g. SQLite in tests).
JSONVariant = JSON().with_variant(JSONB, "postgresql")
