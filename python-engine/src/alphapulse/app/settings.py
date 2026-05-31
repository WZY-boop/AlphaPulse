"""Application settings."""

from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import ConfigDict


class Settings(BaseSettings):
    """应用配置."""
    
    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=False,
    )
    
    # Data directory
    data_dir: Path = Path("./data")
    parquet_dir: Path = Path("./data/parquet")
    duckdb_path: Path = Path("./data/duckdb/alphapulse.duckdb")
    
    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000


settings = Settings()
