from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from cryptography.fernet import Fernet
from dotenv import load_dotenv

API_DIR = Path(__file__).resolve().parent.parent
load_dotenv(API_DIR / ".env")


def _list(name: str, default: str) -> list[str]:
    return [x.strip() for x in os.getenv(name, default).split(",") if x.strip()]


def _secret_key(data_dir: Path) -> bytes:
    """Fernet key used to encrypt stored Academia cookies. Set API_SECRET_KEY in
    production; in development a key is generated once into data/secret.key."""
    env = os.getenv("API_SECRET_KEY")
    if env:
        # Accept any string (e.g. a host-generated secret): derive a valid
        # 32-byte url-safe-base64 Fernet key from it, deterministically.
        import base64
        import hashlib

        return base64.urlsafe_b64encode(hashlib.sha256(env.encode()).digest())
    path = data_dir / "secret.key"
    if path.exists():
        return path.read_bytes().strip()
    key = Fernet.generate_key()
    path.write_bytes(key)
    return key


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    secret_key: bytes
    cors_origins: list[str]
    cookie_secure: bool
    session_ttl_days: int
    cache_ttl_seconds: int
    login_rate_per_minute: int
    demo_mode: bool
    chat_api_base: str
    chat_api_key: str | None
    chat_model: str
    # Academia page names. Empty means use the built-in defaults/candidates.
    page_attendance: str
    page_courses: str
    page_unified: str  # may contain {batch}
    page_planner: str
    min_attendance: float = 75.0


def load_settings() -> Settings:
    data_dir = Path(os.getenv("API_DATA_DIR", API_DIR / "data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    return Settings(
        data_dir=data_dir,
        secret_key=_secret_key(data_dir),
        cors_origins=_list("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"),
        cookie_secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        session_ttl_days=int(os.getenv("SESSION_TTL_DAYS", "7")),
        cache_ttl_seconds=int(os.getenv("CACHE_TTL_SECONDS", "600")),
        login_rate_per_minute=int(os.getenv("LOGIN_RATE_PER_MINUTE", "8")),
        demo_mode=os.getenv("DEMO_MODE", "false").lower() == "true",
        chat_api_base=os.getenv("CHAT_API_BASE", "https://api.groq.com/openai/v1").rstrip("/"),
        chat_api_key=os.getenv("CHAT_API_KEY") or os.getenv("GROQ_API_KEY") or None,
        chat_model=os.getenv("CHAT_MODEL", "openai/gpt-oss-120b"),
        page_attendance=os.getenv("ACADEMIA_PAGE_ATTENDANCE", "My_Attendance"),
        page_courses=os.getenv("ACADEMIA_PAGE_COURSES", ""),
        page_unified=os.getenv("ACADEMIA_PAGE_UNIFIED", ""),
        page_planner=os.getenv("ACADEMIA_PAGE_PLANNER", ""),
    )


settings = load_settings()
