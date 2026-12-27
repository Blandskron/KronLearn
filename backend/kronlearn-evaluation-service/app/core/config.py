from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de kronlearn-evaluation-service."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "KronLearn-Core-Evaluation-Service"
    API_V1_PREFIX: str = "/api/v1"
    ENV: str = "dev"

    DATABASE_URL: str = "sqlite:///./evaluation.db"
    JWT_PUBLIC_KEY_PATH: str = "./keys/jwt_public.pem"
    KRONIAM_SERVER_URL: str = ""
    KRONIAM_ISSUER: str = ""
    KRONIAM_RESOURCE: str = "http://localhost:4200"
    KRONIAM_API_CLIENT_ID: str = ""
    KRONIAM_API_CLIENT_SECRET: str = ""
    KRONIAM_ALLOWED_ORGANIZATIONS: str = ""
    KRONIAM_ADMIN_SUBS: str = ""
    CORS_ALLOW_ORIGINS: str = "http://localhost:4200"

    LLM_PROVIDER: str = ""
    LLM_BASE_URL: str = ""
    LLM_MODEL: str = ""
    LLM_API_KEY: str = ""
    LLM_FALLBACK_CHAIN: str = "groq,ollama,deterministic"
    LLM_TEMPERATURE: float = 0.4
    LLM_MAX_TOKENS: int = 1200

    # learner-profile: consulta de consentimientos (ConsentChecker).
    PROFILE_URL: str = "http://profile:8001"
    CURRICULUM_URL: str = "http://curriculum:8007"
    INTERNAL_API_KEYS: str = ""
    IA_EVALUATION_TOKEN: str = ""
    # Servicios (identidad `servicio:secreto` de INTERNAL_API_KEYS) que pueden pedir preguntas de un nivel.
    QUESTION_GENERATION_ALLOWED_SERVICES: str = "levels"
    # Tope por petición, menor que el de learning-paths (25 s): al vencer responde fallback, nunca inventa preguntas.
    QUESTION_GENERATION_TIMEOUT_SECONDS: float = 20.0

    @property
    def question_generation_services(self) -> set[str]:
        return {s.strip() for s in self.QUESTION_GENERATION_ALLOWED_SERVICES.split(",") if s.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
