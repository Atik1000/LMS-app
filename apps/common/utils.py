"""Shared utility helpers (YouTube parsing, code generation, etc.)."""
import re
import secrets
from urllib.parse import urlparse, parse_qs

# Matches the 11-char YouTube video id inside almost any YouTube URL form.
_YT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def extract_youtube_id(url: str) -> str | None:
    """Extract the YouTube video ID from any common URL form.

    Supports:
        https://youtu.be/XXXXXXXXXXX
        https://www.youtube.com/watch?v=XXXXXXXXXXX
        https://www.youtube.com/embed/XXXXXXXXXXX
        https://www.youtube.com/shorts/XXXXXXXXXXX
        or a bare 11-char ID.
    Returns ``None`` when no valid ID can be found.
    """
    if not url:
        return None
    url = url.strip()

    # Already a bare id?
    if _YT_ID_RE.match(url):
        return url

    parsed = urlparse(url)
    host = (parsed.netloc or "").lower()

    if "youtu.be" in host:
        candidate = parsed.path.lstrip("/").split("/")[0]
        return candidate if _YT_ID_RE.match(candidate) else None

    if "youtube.com" in host or "youtube-nocookie.com" in host:
        # watch?v=ID
        query = parse_qs(parsed.query)
        if "v" in query and _YT_ID_RE.match(query["v"][0]):
            return query["v"][0]
        # /embed/ID  |  /shorts/ID  |  /v/ID
        parts = [p for p in parsed.path.split("/") if p]
        for i, part in enumerate(parts):
            if part in ("embed", "shorts", "v") and i + 1 < len(parts):
                candidate = parts[i + 1]
                return candidate if _YT_ID_RE.match(candidate) else None
    return None


def youtube_embed_url(video_id: str) -> str:
    """Return a privacy-enhanced embed URL for the given video id."""
    return f"https://www.youtube-nocookie.com/embed/{video_id}"


def youtube_thumbnail_url(video_id: str) -> str:
    return f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"


def generate_code(prefix: str = "", length: int = 10) -> str:
    """Generate a random uppercase alphanumeric code (e.g. order/cert numbers)."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    body = "".join(secrets.choice(alphabet) for _ in range(length))
    return f"{prefix}{body}"
