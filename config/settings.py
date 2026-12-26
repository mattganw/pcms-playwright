from pydantic import HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8"
    )

    base_url: HttpUrl
    email_address: SecretStr
    password: SecretStr
    headless: bool


settings = Settings()