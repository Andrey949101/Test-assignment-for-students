from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    data_path: str = "data.csv"

    openrouter_api_key: str | None = None
    openrouter_model: str = "meta-llama/llama-3-8b-instruct"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()