import os
from dotenv import load_dotenv

load_dotenv()


def get_keywords() -> list[str]:
    raw = os.getenv("KEYWORDS", "")
    return [k.strip() for k in raw.split(",") if k.strip()]


CONFIG = {
    "linkedin": {
        "email": os.getenv("LINKEDIN_EMAIL"),
        "password": os.getenv("LINKEDIN_PASSWORD"),
    },
    "smtp": {
        "host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
        "port": int(os.getenv("SMTP_PORT", "587")),
        "user": os.getenv("SMTP_USER"),
        "password": os.getenv("SMTP_PASSWORD"),
        "from": os.getenv("EMAIL_FROM"),
        "to": os.getenv("EMAIL_TO"),
    },
    "keywords": get_keywords(),
    "digest_time": os.getenv("DIGEST_TIME", "08:00"),
    "max_posts_per_keyword": int(os.getenv("MAX_POSTS_PER_KEYWORD", "10")),
}
