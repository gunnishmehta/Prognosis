from sqlalchemy import create_engine

from app.config import settings

# statement_timeout is enforced by Postgres itself; read-only role is enforced
# by grants. Both belong to the app connection, not the LLM.
engine = create_engine(
    settings.database_url,
    connect_args={
        "options": (
            f"-c statement_timeout={settings.statement_timeout_ms} "
            "-c default_transaction_read_only=on"
        )
    },
    pool_pre_ping=True,
)
