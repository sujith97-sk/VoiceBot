import os
from pydantic import BaseModel


class Settings(BaseModel):
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    WEATHER_API_KEY: str = os.getenv("WEATHER_API_KEY", "")
    WEATHER_PROVIDER: str = os.getenv("WEATHER_PROVIDER", "openweathermap")
    APP_NAME: str = os.getenv("APP_NAME", "EN–TA Voice Assistant")


settings = Settings()
