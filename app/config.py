from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True, env_ignore_empty=True
    )


class MigrationSettings(Environment):
    migration_database_url: SecretStr


class Settings(Environment):
    database_url: SecretStr
    operator_api_key: SecretStr
    reviewer_api_key: SecretStr
    gemini_api_key: SecretStr | None = None
    gemini_model: str | None = None

    @field_validator("operator_api_key", "reviewer_api_key")
    @classmethod
    def valid_key(cls, key: SecretStr) -> SecretStr:
        value = key.get_secret_value()
        if not value or not all(33 <= ord(c) <= 126 for c in value):
            raise ValueError("Expected a nonempty printable API key without spaces")
        return key

    @model_validator(mode="after")
    def distinct_keys(self):
        if self.operator_api_key == self.reviewer_api_key:
            raise ValueError("Distinct API keys are required")
        return self
