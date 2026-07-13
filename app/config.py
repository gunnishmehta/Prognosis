from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    admin_database_url: str = ""
    llm_backend: str = "ollama"
    ollama_host: str = "http://localhost:11434"
    llm_model: str = "qwen2.5-coder:7b"
    max_row_limit: int = 1000
    statement_timeout_ms: int = 5000


settings = Settings()
