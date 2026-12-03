from pathlib import Path

from core.config import Settings, get_settings

ENV_EXAMPLE = Path(__file__).parents[3] / ".env.example"  # общий .env в корне проекта

COMPOSE_ONLY_KEYS = {
    # ключи, которые нужны контейнерам observability, а не приложению
    "POSTGRES_PASSWORD",
    "LANGFUSE_INIT_ORG_ID",
    "LANGFUSE_INIT_ORG_NAME",
    "LANGFUSE_INIT_PROJECT_ID",
    "LANGFUSE_INIT_PROJECT_NAME",
    "LANGFUSE_INIT_USER_EMAIL",
    "LANGFUSE_INIT_USER_NAME",
    "LANGFUSE_INIT_USER_PASSWORD",
}


def example_keys() -> set[str]:
    """Ключи из .env.example без комментариев и пустых строк."""
    lines = ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
    return {line.split("=", 1)[0].strip() for line in lines if "=" in line and not line.strip().startswith("#")}


def setting_keys() -> set[str]:
    """Все псевдонимы полей Settings."""
    return {field.alias for field in Settings.model_fields.values() if field.alias}


def test_env_example_lists_every_setting() -> None:
    assert setting_keys() - example_keys() == set()  # ни один ключ схемы не пропущен


def test_env_example_has_only_setting_and_compose_keys() -> None:
    assert example_keys() - setting_keys() - COMPOSE_ONLY_KEYS == set()  # лишних ключей нет


def test_settings_ignore_unknown_variables() -> None:
    settings = Settings(COMPOSE_PROFILES="phoenix")  # переменная compose, не приложения

    assert settings.log_level == "INFO"


def test_get_settings_returns_singleton() -> None:
    assert get_settings() is get_settings()
