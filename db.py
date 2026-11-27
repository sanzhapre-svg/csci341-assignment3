"""Database helpers: engine, schema creation, seeding, reset, row counts."""
import os
from pathlib import Path
from sqlalchemy import create_engine, text

BASE = Path(__file__).parent
TABLES = ["app_user", "author", "author_research_area", "reviewer", "reviewer_expertise",
          "conference", "conference_host", "conference_reviewer", "track", "conference_session",
          "paper", "paper_keyword", "paper_author", "paper_version", "review"]


def get_engine():
    url = os.environ.get("DATABASE_URL",
                         "postgresql+psycopg2://postgres:postgres@localhost:5432/conference_db")
    for old in ("postgres://", "postgresql://"):          # hosting providers use these prefixes
        if url.startswith(old):
            url = "postgresql+psycopg2://" + url[len(old):]
    return create_engine(url, future=True, pool_pre_ping=True)


def _run_file(engine, name):
    sql = (BASE / name).read_text(encoding="utf-8")
    raw = engine.raw_connection()                           # script with several statements
    try:
        with raw.cursor() as cur:
            cur.execute(sql)
        raw.commit()
    finally:
        raw.close()


def create_schema(engine):
    """Task 1: tables + constraints (schema.sql) and the view (view.sql)."""
    _run_file(engine, "schema.sql")
    _run_file(engine, "view.sql")


def seed(engine):
    """Task 2: insert the sample data (seed.sql)."""
    _run_file(engine, "seed.sql")


def reset(engine):
    """Restore the original dataset: drops and recreates everything, then re-seeds."""
    create_schema(engine)
    seed(engine)


def row_counts(engine):
    with engine.connect() as c:
        return {t: c.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar() for t in TABLES}


if __name__ == "__main__":
    e = get_engine()
    reset(e)
    for t, n in row_counts(e).items():
        print(f"{t:22s}{n}")
