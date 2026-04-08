from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    GROQ_API_KEY: str
    MODEL: str = "llama-3.1-8b-instant"
    REDIS_URL: str

    class Config:
        env_file = ".env"

settings = Settings()