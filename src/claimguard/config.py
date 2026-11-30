"""Settings for ClaimGuard, read from the environment.

Why this file exists: every knob (database path, Groq key, model
name) lives here, so no other module reads os.environ directly.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Runtime settings with safe defaults for a no-key demo."""

    database_path: str = "data/claimguard.db"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    host: str = "127.0.0.1"
    port: int = 8000

    model_config = {"env_file": ".env", "env_prefix": "CLAIMGUARD_"}


def get_settings() -> Settings:
    """Return the current settings."""
    return Settings()
