"""Application configuration loaded from environment variables."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for API server, database, and data providers."""

    app_name: str = "Kline Service"
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    data_provider: str = "demo"

    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_db: str = "kline"

    jvquant_token: str = ""
    jvquant_market: str = "ab"
    jvquant_cate: str = "stock"
    jvquant_fq: str = "不复权"
    jvquant_log_level: int = 20

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def mysql_url(self) -> str:
        """Build SQLAlchemy MySQL URL from settings.

        Returns:
            SQLAlchemy DSN string.
        """
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}?charset=utf8mb4"
        )


settings = Settings()


if __name__ == "__main__":
    masked_url = settings.mysql_url.replace(settings.mysql_password, "***") if settings.mysql_password else settings.mysql_url
    print("app_name:", settings.app_name)
    print("app_env:", settings.app_env)
    print("data_provider:", settings.data_provider)
    print("mysql_url:", masked_url)
