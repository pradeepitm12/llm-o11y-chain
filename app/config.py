"""Configuration management for the application."""
import os
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # OpenAI
    openai_api_key: str
    
    # SigNoz
    signoz_endpoint: Optional[str] = "https://ingest.us.signoz.cloud:443/v1/traces"
    signoz_ingestion_key: Optional[str] = None
    
    # Datadog (ddtrace)
    datadog_api_key: Optional[str] = None
    datadog_app_key: Optional[str] = None  # Optional, but recommended for LLM Observability
    datadog_site: Optional[str] = "datadoghq.com"
    # LLM Observability is enabled via LLMObs.enable() in datadog_setup.py
    
    # Langfuse
    langfuse_secret_key: Optional[str] = None
    langfuse_public_key: Optional[str] = None
    langfuse_base_url: Optional[str] = "https://cloud.langfuse.com"
    
    # Braintrust
    braintrust_api_key: Optional[str] = None
    braintrust_project_name: str = "llm-o11y-langchain"
    
    # OpenTelemetry
    otel_service_name: str = "llm-o11y-langchain"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()





