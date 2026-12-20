"""Customer identity, signed token issuance, and ownership enforcement."""

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Customer

TOKEN_TTL_SECONDS = 86400  # 24 hours for demo sessions


@dataclass(frozen=True)
class AuthIdentity:
    """Verified caller identity extracted from a signed bearer token."""

    role: str  # "customer" | "admin"
    customer_id: str | None


def _sign_payload(payload_b64: str, secret: str) -> str:
    sig = hmac.new(secret.encode("utf-8"), payload_b64.encode("utf-8"), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")


def create_access_token(role: str, customer_id: str | None = None) -> str:
    """Create an HMAC-SHA256 signed bearer token bound to a role and optional customer_id."""
    settings = get_settings()
    payload = {
        "role": role,
        "customer_id": customer_id,
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = _sign_payload(payload_b64, settings.auth_secret_key)
    return f"{payload_b64}.{sig}"


def verify_access_token(token: str) -> AuthIdentity:
    """Verify token signature and expiration, returning AuthIdentity or raising 401."""
    settings = get_settings()
    parts = token.split(".")
    if len(parts) != 2:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token format.",
        )

    payload_b64, provided_sig = parts
    expected_sig = _sign_payload(payload_b64, settings.auth_secret_key)
    if not hmac.compare_digest(provided_sig, expected_sig):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token signature.",
        )

    padding = "=" * (-len(payload_b64) % 4)
    try:
        decoded = base64.urlsafe_b64decode(payload_b64 + padding).decode("utf-8")
        payload = json.loads(decoded)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed authentication token.",
        ) from exc

    if int(payload.get("exp", 0)) < int(time.time()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
        )

    role = payload.get("role")
    if role not in ("customer", "admin"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid role in token.",
        )

    return AuthIdentity(role=role, customer_id=payload.get("customer_id"))


def get_current_identity(
    authorization: str | None = Header(default=None),
) -> AuthIdentity:
    """Extract and verify the Bearer token from the Authorization header."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization Bearer token.",
        )
    token = authorization.split(" ", 1)[1].strip()
    return verify_access_token(token)


def require_admin(identity: AuthIdentity = Depends(get_current_identity)) -> AuthIdentity:
    """Require an admin/operator role token."""
    if identity.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required for this resource.",
        )
    return identity


def enforce_customer_ownership(
    target_customer_id: str,
    identity: AuthIdentity,
    db: Session,
) -> Customer:
    """Enforce that the caller owns target_customer_id (or is admin) and customer exists."""
    if identity.role == "customer":
        if identity.customer_id != target_customer_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: you cannot access another customer's billing data.",
            )
    elif identity.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized role.",
        )

    customer = db.get(Customer, target_customer_id)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer '{target_customer_id}' not found.",
        )
    return customer
