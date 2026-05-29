import os
from typing import List
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "AgroSense AI"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "supersecretkey_change_in_production_1234567890"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Database Configurations
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "agrosense_db"
    POSTGRES_PORT: str = "5432"
    
    # Twilio Configurations
    TWILIO_ACCOUNT_SID: str = "ACmockaccountsid0000000000000000"
    TWILIO_AUTH_TOKEN: str = "mockauthtoken0000000000000000"
    TWILIO_PHONE_NUMBER: str = "+15005550006"
    
    # CORS Origins
    BACKEND_CORS_ORIGINS: List[str] = ["*"]

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    class Config:
        case_sensitive = True
        env_file = ".env"

settings = Settings()
