from app.schema_introspect import get_schema_prompt, ALLOWED_TABLES


def test_schema_prompt_includes_all_allowed_tables():
    prompt = get_schema_prompt()
    for table in ALLOWED_TABLES:
        assert f"TABLE {table} (" in prompt


def test_schema_prompt_includes_known_columns():
    prompt = get_schema_prompt()
    assert "provider_id" in prompt
    assert "claim_amount" in prompt
