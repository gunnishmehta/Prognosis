import pytest

from app.sql_guard import validate_and_harden, UnsafeQueryError


def test_rejects_delete():
    with pytest.raises(UnsafeQueryError):
        validate_and_harden("DELETE FROM claims", max_limit=1000)


def test_rejects_drop():
    with pytest.raises(UnsafeQueryError):
        validate_and_harden("DROP TABLE patients", max_limit=1000)


def test_rejects_update():
    with pytest.raises(UnsafeQueryError):
        validate_and_harden("UPDATE claims SET paid_amount = 0", max_limit=1000)


def test_rejects_multiple_statements():
    with pytest.raises(UnsafeQueryError):
        validate_and_harden("SELECT 1; DROP TABLE patients;", max_limit=1000)


def test_rejects_non_whitelisted_table():
    with pytest.raises(UnsafeQueryError):
        validate_and_harden("SELECT * FROM pg_user", max_limit=1000)


def test_rejects_delete_hidden_in_cte():
    with pytest.raises(UnsafeQueryError):
        validate_and_harden(
            "WITH x AS (DELETE FROM claims RETURNING *) SELECT * FROM x",
            max_limit=1000,
        )


def test_adds_limit_when_missing():
    sql = validate_and_harden("SELECT * FROM providers", max_limit=500)
    assert "LIMIT 500" in sql.upper()


def test_tightens_limit_when_too_large():
    sql = validate_and_harden("SELECT * FROM providers LIMIT 999999", max_limit=500)
    assert "LIMIT 500" in sql.upper()


def test_keeps_limit_when_within_bounds():
    sql = validate_and_harden("SELECT * FROM providers LIMIT 10", max_limit=500)
    assert "LIMIT 10" in sql.upper()
