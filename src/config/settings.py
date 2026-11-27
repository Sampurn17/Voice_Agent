from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    deepgram_api_key: str | None = None
    cohere_api_key: str | None = None
    pinecone_api_key: str | None = None
    vapi_api_key: str | None = None
    vapi_api_url: str = "https://api.vapi.ai"
    vapi_public_key: str | None = None
    vapi_assistant_id: str | None = None
    host: str = "0.0.0.0"
    port: int = 8000

    class Config:
        env_file = ".env"
        extra = "ignore"

# Backwards compatibility alias
VapiSettings = Settings
