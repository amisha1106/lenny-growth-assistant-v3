from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    llm_provider: str = "ollama"
    database_url: str = "postgresql+psycopg://lenny:lenny@db:5432/lenny"
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_chat_model: str = "qwen2.5:0.5b-instruct"
    ollama_embed_model: str = "nomic-embed-text"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-5"
    top_k: int = 5
    chunk_size: int = 1200
    chunk_overlap: int = 200
    lenny_data_url: str = "https://github.com/LennysNewsletter/lennys-newsletterpodcastdata.git"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def provider(self) -> str:
        return self.llm_provider.strip().lower()


settings = Settings()
