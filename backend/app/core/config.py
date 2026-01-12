"""Configuration management."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""

    # API Settings
    app_name: str = "archmap"
    app_version: str = "0.1.0"
    api_prefix: str = "/api/v1"

    # LLM Settings (OpenAI or OpenRouter)
    openai_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None
    llm_provider: str = "openai"  # "openai" or "openrouter"
    default_model: str = "gpt-4o"  # or "anthropic/claude-3.5-sonnet" for OpenRouter
    max_tokens: int = 4096

    # Repository Settings
    temp_repo_dir: str = "/tmp/archmap_repos"
    max_repo_size_mb: int = 500

    # Analysis Settings
    max_files_to_analyze: int = 100
    ignored_dirs: list[str] = [
        "node_modules",
        "venv",
        ".venv",
        "env",
        ".git",
        "__pycache__",
        "dist",
        "build",
        ".next",
        "coverage",
    ]

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
