"""Create all tables directly from the models (quick start for development).

    python -m scripts.init_db

For versioned migrations use Alembic instead (see README).
"""
from app.db.base import Base
from app.db.session import engine
import app.models  # noqa: F401  (registers every table on Base.metadata)

if __name__ == "__main__":
    Base.metadata.create_all(engine)
    print("Created tables:", ", ".join(sorted(Base.metadata.tables)))
