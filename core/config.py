import os
from urllib.parse import quote_plus

from dotenv import load_dotenv
load_dotenv()

def _clean(value: str | None) -> str:
    if value is None:
        return ""
    value = value.strip()
    if (value.startswith('"') and value.endswith('"')) or (
        value.startswith("'") and value.endswith("'")
    ):
        value = value[1:-1]
    return value.strip()


DB_USER = _clean(os.getenv("DB_USER"))
DB_PASS = _clean(os.getenv("DB_PASS"))
DB_HOST = _clean(os.getenv("DB_HOST", "localhost"))
DB_PORT = _clean(os.getenv("DB_PORT", "27017"))
DB_AUTH = _clean(os.getenv("DB_AUTH"))

if DB_USER and DB_PASS:
    auth = f"{quote_plus(DB_USER)}:{quote_plus(DB_PASS)}@"
else:
    auth = ""

base_uri = f"mongodb://{auth}{DB_HOST}:{DB_PORT}"

if DB_AUTH:
    DB_URI = f"{base_uri}/?authSource={DB_AUTH}"
else:
    DB_URI = base_uri


class Config:
    DB_URI = DB_URI
    # xai client
    XAI_API = os.getenv('XAI_API_KEY')
    XAI_CHAT_MODEL = os.getenv('XAI_CHAT_MODEL')

    # email
    SENDGRID_API_KEY = os.getenv('SENDGRID_API_KEY')
    SENDGRID_EMAIL_FROM = os.getenv("SENDGRID_EMAIL_FROM", "")
    SUPPORT_DESK_EMAILS = [
        e.strip() for e in os.getenv("SUPPORT_DESK_EMAILS", "").split(",") if e.strip()
    ]
