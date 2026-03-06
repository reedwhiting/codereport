import os
from pathlib import Path

from pydantic_settings import BaseSettings

_project_root = Path(__file__).parent.parent
_db_path = _project_root / "data" / "buildcode.db"


class Settings(BaseSettings):
    database_url: str = f"sqlite:///{_db_path}"
    geocodio_api_key: str = ""
    ziptax_api_key: str = ""

    class Config:
        env_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")


settings = Settings()
