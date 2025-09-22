from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    APP_NAME: str = Field(..., env="APP_NAME")
    APP_VERSION: str = Field(..., env="APP_VERSION")
    OPENAI_API_KEY: str = Field(..., env="OPENAI_API_KEY")   

    FILE_ALLOWED_TYPES: list
    FIXED_SIZE: int 
    FILE_DEFAULT_CHUNK_SIZE:int
    
    class Config:
        env_file = ".env"

def get_settings():
    return Settings()