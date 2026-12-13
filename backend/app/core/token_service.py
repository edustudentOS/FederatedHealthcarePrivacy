import hashlib
import secrets
import uuid

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.refresh_token import RefreshToken


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(64)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_refresh_token(
    db: Session,
    user_id: uuid.UUID,
) -> str:
    raw_token = generate_refresh_token()

    expires_at = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )

    record = RefreshToken(
        user_id=user_id,
        token_hash=hash_refresh_token(raw_token),
        expires_at=expires_at,
    )

    db.add(record)
    db.flush()

    return raw_token


def rotate_refresh_token(
    db: Session,
    raw_token: str,
) -> tuple[uuid.UUID, str] | None:
    """
    Revoke the old token and create a replacement.

    The caller must commit the transaction after this function
    succeeds. A row lock prevents concurrent refresh operations
    from successfully rotating the same token.
    """

    token_hash = hash_refresh_token(raw_token)

    record = db.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )

    if record is None:
        return None

    now = datetime.now(timezone.utc)

    if record.revoked_at is not None:
        return None

    if record.expires_at <= now:
        return None

    user_id = record.user_id

    record.revoked_at = now

    replacement = create_refresh_token(db, user_id)

    return user_id, replacement


def revoke_refresh_token(
    db: Session,
    raw_token: str,
) -> uuid.UUID | None:
    token_hash = hash_refresh_token(raw_token)

    record = db.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )

    if record is None or record.revoked_at is not None:
        return None

    record.revoked_at = datetime.now(timezone.utc)

    return record.user_id