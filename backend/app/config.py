"""Configuração central (variáveis de ambiente / .env)."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "SABER CIENTÍFICO"
    # Banco / cache / índice. Sem as URLs, a aplicação usa SQLite, memória e desativa o índice.
    database_url: str = "sqlite+aiosqlite:///./saber.db"
    redis_url: str | None = None
    opensearch_url: str | None = None
    opensearch_index: str = "saber-documentos"
    cache_ttl_seconds: int = 3600

    # Identificação educada junto às APIs (recomendada por NCBI, OpenAlex e Crossref).
    contact_email: str | None = None
    user_agent: str = "SaberCientifico/1.0 (plataforma de pesquisa bibliografica)"
    request_timeout: float = 20.0

    # Chaves opcionais (aumentam limites) ou obrigatórias (fontes com credencial).
    ncbi_api_key: str | None = None
    openalex_api_key: str | None = None
    semantic_scholar_api_key: str | None = None
    core_api_key: str | None = None
    bvs_api_key: str | None = None
    epo_ops_key: str | None = None
    epo_ops_secret: str | None = None
    elsevier_api_key: str | None = None  # Scopus
    elsevier_inst_token: str | None = None
    wos_api_key: str | None = None  # Web of Science Starter API
    dimensions_api_key: str | None = None

    # IA (Claude). Sem chave, os módulos usam métodos determinísticos baseados nas fontes.
    anthropic_api_key: str | None = None
    ai_model: str = "claude-opus-5-5"

    cors_origins: str = "http://localhost:3000"


def _async_db_url(url: str) -> str:
    """Hospedagens (Render, Heroku, Railway) fornecem postgres:// ou postgresql://; o SQLAlchemy assíncrono precisa do driver asyncpg."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+asyncpg://" + url[len(prefix):]
    return url


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.database_url = _async_db_url(s.database_url)
    return s
