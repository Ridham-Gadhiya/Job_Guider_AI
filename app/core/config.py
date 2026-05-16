import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    DATABASE_URL = os.getenv("DATABASE_URL")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret")
    ALGORITHM = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_HOURS = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_HOURS", "24")
    )
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"

    @property
    def is_production(self):
        return not self.DEBUG


settings = Settings()