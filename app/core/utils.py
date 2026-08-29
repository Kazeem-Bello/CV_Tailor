import hashlib
import re
import secrets
import string
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, Request, UploadFile, status

from app.core.config import settings

# Six scoring dimensions from the UI prototype (application-tailor-ui.html -> DIMS).
# Values sum to 100.
DIMENSION_MAX: dict[str, int] = {
    "experience": 20,
    "skills": 20,
    "domain": 15,
    "behavioural": 15,
    "evidence": 15,
    "keywords": 15,
}

CV_UPLOAD_TYPES = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
}


def generate_id(prefix: str) -> str:
    characters = string.ascii_uppercase + string.digits
    random_part = "".join(secrets.choice(characters) for _ in range(6))
    return f"CVT-{prefix}-{random_part}"


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text or ""))


def clamp_dimension_scores(scores: dict[str, int]) -> dict[str, int]:
    """Force each dimension into [0, max] and drop unknown keys."""
    cleaned: dict[str, int] = {}
    for key, maximum in DIMENSION_MAX.items():
        raw = int(scores.get(key, 0) or 0)
        cleaned[key] = max(0, min(raw, maximum))
    return cleaned


def total_score(scores: dict[str, int]) -> int:
    return sum(clamp_dimension_scores(scores).values())


async def save_upload_file(upload_file: UploadFile, sub_dir: str, filename: str) -> Path:
    dir_path = settings.UPLOAD_DIR / sub_dir.strip("/")
    dir_path.mkdir(parents=True, exist_ok=True)
    file_path = dir_path / filename
    content = await upload_file.read()
    with open(file_path, "wb") as f:
        f.write(content)
    return file_path


def save_bytes(data: bytes, sub_dir: str, filename: str) -> tuple[Path, str]:
    """Persist raw bytes under media/<sub_dir>/<filename>; return (path, /media url)."""
    dir_path = settings.UPLOAD_DIR / sub_dir.strip("/")
    dir_path.mkdir(parents=True, exist_ok=True)
    file_path = dir_path / filename
    with open(file_path, "wb") as f:
        f.write(data)
    return file_path, f"/media/{sub_dir.strip('/')}/{filename}"


def unique_filename(original_name: str | None, fallback_ext: str = "") -> str:
    ext = Path(original_name).suffix if original_name else fallback_ext
    return f"{uuid4().hex}{ext}"


def get_client_ip(request: Request) -> str | None:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None


def get_user_agent(request: Request) -> str | None:
    return request.headers.get("user-agent")


def ensure_cv_upload(upload_file: UploadFile) -> str:
    """Validate a master-CV upload and return its extension."""
    if not upload_file or not upload_file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No file uploaded"
        )
    ext = CV_UPLOAD_TYPES.get(upload_file.content_type or "")
    if not ext:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF or DOCX CVs are accepted",
        )
    return ext
