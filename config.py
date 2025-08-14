import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    INTUIT_CLIENT_ID: str = os.getenv("INTUIT_CLIENT_ID", "")
    INTUIT_CLIENT_SECRET: str = os.getenv("INTUIT_CLIENT_SECRET", "")
    INTUIT_REDIRECT_URI: str = os.getenv("INTUIT_REDIRECT_URI", "http://localhost:8000/auth/callback")
    QBO_ENV: str = os.getenv("QBO_ENV", "sandbox")
    DEFAULT_REALM_ID: str | None = os.getenv("QBO_REALM_ID")

    OAUTH_AUTHORIZE_URL = "https://appcenter.intuit.com/connect/oauth2"
    OAUTH_TOKEN_URL = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"

    @property
    def qbo_api_base(self) -> str:
        if self.QBO_ENV == "production":
            return "https://quickbooks.api.intuit.com/v3/company"
        return "https://sandbox-quickbooks.api.intuit.com/v3/company"

    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost:5432/rrhh_qbo")

settings = Settings()
