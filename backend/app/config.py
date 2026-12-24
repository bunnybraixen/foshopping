from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://foshopping:foshopping@localhost:5432/foshopping"
    # False while the app is served over plain HTTP on the home network.
    # Must be True once it is behind HTTPS.
    cookie_secure: bool = False
    session_days: int = 180
    static_dir: Path = Path("static")


settings = Settings()
