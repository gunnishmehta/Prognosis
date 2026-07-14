from app.llm import extract_sql


def test_extracts_sql_from_fenced_block_with_language_tag():
    raw = "```sql\nSELECT * FROM providers;\n```"
    assert extract_sql(raw) == "SELECT * FROM providers"


def test_extracts_sql_from_fenced_block_without_language_tag():
    raw = "```\nSELECT 1;\n```"
    assert extract_sql(raw) == "SELECT 1"


def test_returns_raw_text_when_no_fence_present():
    raw = "SELECT 1;"
    assert extract_sql(raw) == "SELECT 1"


def test_strips_surrounding_whitespace():
    raw = "```sql\n   SELECT 1;   \n```"
    assert extract_sql(raw) == "SELECT 1"


def test_handles_unclosed_fence_by_returning_raw_text():
    raw = "```sql\nSELECT * FROM providers"
    assert extract_sql(raw) == "```sql\nSELECT * FROM providers"
