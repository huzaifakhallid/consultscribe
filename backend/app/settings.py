"""App configuration. Every value is required: a missing one stops startup."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import StringConstraints
from pydantic_settings import BaseSettings, SettingsConfigDict

Required = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_ENV, extra="ignore")

    groq_api_key: Required
    stt_model: Required
    llm_model: Required
    fhir_base_url: Required
    rxnorm_base_url: Required
    database_path: Path
    audio_dir: Path
    demo_password: Required
    session_secret: Required
    frontend_dist: Path | None = None  # set in the deployed image only


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
