from sqlalchemy import text
from app.db.session import Base, IS_SQLITE, engine, has_pgvector

PG_TRIGGER_SQL = """
CREATE OR REPLACE FUNCTION prevent_immutable_mutation()
RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'ERROR: Immutable record cannot be modified or deleted on table %', TG_TABLE_NAME;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_note_immutable ON note;
CREATE TRIGGER trg_note_immutable
BEFORE UPDATE OR DELETE ON note
FOR EACH ROW EXECUTE FUNCTION prevent_immutable_mutation();

DROP TRIGGER IF EXISTS trg_log_line_immutable ON log_line;
CREATE TRIGGER trg_log_line_immutable
BEFORE UPDATE OR DELETE ON log_line
FOR EACH ROW EXECUTE FUNCTION prevent_immutable_mutation();
"""

SQLITE_TRIGGERS = [
    """CREATE TRIGGER IF NOT EXISTS trg_note_immutable_upd BEFORE UPDATE ON note
       BEGIN SELECT RAISE(ABORT, 'ERROR: Immutable record cannot be modified on table note'); END;""",
    """CREATE TRIGGER IF NOT EXISTS trg_note_immutable_del BEFORE DELETE ON note
       BEGIN SELECT RAISE(ABORT, 'ERROR: Immutable record cannot be deleted on table note'); END;""",
    """CREATE TRIGGER IF NOT EXISTS trg_log_line_immutable_upd BEFORE UPDATE ON log_line
       BEGIN SELECT RAISE(ABORT, 'ERROR: Immutable record cannot be modified on table log_line'); END;""",
    """CREATE TRIGGER IF NOT EXISTS trg_log_line_immutable_del BEFORE DELETE ON log_line
       BEGIN SELECT RAISE(ABORT, 'ERROR: Immutable record cannot be deleted on table log_line'); END;""",
]


def run_migrations():
    if has_pgvector():
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        if IS_SQLITE:
            cols = {r[1] for r in conn.execute(text('PRAGMA table_info("case")')).fetchall()}
            if "route_meta" not in cols:
                conn.execute(text('ALTER TABLE "case" ADD COLUMN route_meta JSON DEFAULT \'{}\''))
            for stmt in SQLITE_TRIGGERS:
                conn.execute(text(stmt))
        else:
            conn.execute(text('ALTER TABLE "case" ADD COLUMN IF NOT EXISTS route_meta JSONB DEFAULT \'{}\'::jsonb'))
            conn.execute(text(PG_TRIGGER_SQL))
