"""Application settings, loaded from environment / .env."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "FHIRgate"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "sqlite:///./fhirgate.db"

    # FHIR validation
    fhir_version: str = "4.0.1"
    isik_package: str = "de.gematik.isik-basismodul#4.0.3"
    base_profile_package: str = "de.basisprofil.r4"
    validator_tx: str = "n/a"
    # Unset -> local "docker run" transport; set (e.g. by docker-compose) -> HTTP validator service.
    validator_url: str | None = None

    # GenAI explainer (optional)
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-haiku-4-5"


@lru_cache
def get_settings() -> Settings:
    return Settings()
