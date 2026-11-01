"""App configuration. Every value is required: a missing one stops startup."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_ENV, extra="ignore")

    groq_api_key: str
    stt_model: str
    llm_model: str
    fhir_base_url: str
    rxnorm_base_url: str
    database_path: Path
    audio_dir: Path
    demo_password: str
    session_secret: str
    frontend_dist: Path | None = None  # set in the deployed image only


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
