"""Application configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_env: str = "development"
    log_level: str = "INFO"
    uvicorn_workers: int = 4

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/dyslexia"

    # AWS General
    aws_region: str = "us-east-1"

    # S3
    s3_audio_bucket: str = "dyslexia-platform-audio"
    s3_presigned_url_expiry: int = 900  # 15 minutes

    # Cognito
    cognito_user_pool_id: str = ""
    cognito_app_client_id: str = ""
    cognito_jwks_url: str = ""

    # Bedrock (Nova Lite)
    bedrock_model_id: str = "amazon.nova-lite-v1:0"
    bedrock_region: str = "us-east-1"
    bedrock_sentence_temperature: float = 0.7
    bedrock_focus_temperature: float = 0.3

    # Transcribe
    transcribe_media_encoding: str = "pcm"
    transcribe_sample_rate: int = 16000

    # Scoring thresholds
    confidence_floor: float = 0.5
    confidence_uncertain_pct: float = 0.30
    pause_threshold_ms: int = 250
    long_pause_threshold_ms: int = 1000
    wpm_ceiling: float = 150.0
    latency_ceiling: float = 3.0
    pause_ceiling: float = 3000.0
    min_audio_duration: float = 2.0
    max_wpm: float = 300.0

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
