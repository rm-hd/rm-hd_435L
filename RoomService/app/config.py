# Userapp/config.py
from pydantic_settings import BaseSettings
from pydantic import ConfigDict

class Settings(BaseSettings):
    SECRET_KEY: str = "MySuperSecretKeyOf256bit32Chars!aefvheouvhoveuhjoe"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 100000
   
    model_config = ConfigDict(
        env_file=".env",
        extra="ignore"  # Allow extra fields in .env
    )

settings = Settings()