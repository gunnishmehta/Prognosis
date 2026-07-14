import sqlglot
from sqlglot import exp

from app.schema_introspect import ALLOWED_TABLES


class UnsafeQueryError(Exception):
    pass


# expression types that must never appear anywhere in the tree
_FORBIDDEN = (
    exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter,
    exp.TruncateTable, exp.Merge, exp.Grant, exp.Command,
)


def validate_and_harden(raw_sql: str, max_limit: int) -> str:
    try:
        statements = sqlglot.parse(raw_sql, read="postgres")
    except Exception as e:
        raise UnsafeQueryError(f"Could not parse SQL: {e}")

    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        raise UnsafeQueryError("Exactly one statement is allowed.")

    stmt = statements[0]

    # top-level must be a SELECT (or UNION of SELECTs)
    if not isinstance(stmt, (exp.Select, exp.Union)):
        raise UnsafeQueryError("Only SELECT queries are allowed.")

    # no mutating/DDL nodes anywhere (defends against CTE tricks)
    for node in stmt.walk():
        if isinstance(node, _FORBIDDEN):
            raise UnsafeQueryError(f"Forbidden operation: {type(node).__name__}")

    # every referenced table must be whitelisted
    for table in stmt.find_all(exp.Table):
        name = table.name.lower()
        if name not in ALLOWED_TABLES:
            raise UnsafeQueryError(f"Table not allowed: {name}")

    # enforce a row cap (add LIMIT if missing, tighten if too large)
    limit = stmt.args.get("limit")
    if limit is None:
        stmt = stmt.limit(max_limit)
    else:
        try:
            current = int(limit.expression.name)
            if current > max_limit:
                stmt = stmt.limit(max_limit)
        except (AttributeError, ValueError):
            stmt = stmt.limit(max_limit)

    return stmt.sql(dialect="postgres")
