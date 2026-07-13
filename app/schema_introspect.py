from sqlalchemy import text

from app.db import engine

ALLOWED_TABLES = {"providers", "patients", "encounters", "claims"}


def get_schema_prompt() -> str:
    q = text(
        """
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position
        """
    )
    tables: dict[str, list[str]] = {}
    with engine.connect() as c:
        for tname, col, dtype in c.execute(q):
            if tname in ALLOWED_TABLES:
                tables.setdefault(tname, []).append(f"{col} {dtype}")

    lines = []
    for t, cols in tables.items():
        lines.append(f"TABLE {t} (" + ", ".join(cols) + ")")
    return "\n".join(lines)
