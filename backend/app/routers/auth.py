"""Authentication router for issuing demo customer and admin session tokens."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Customer
from app.schemas import AuthTokenRequest, AuthTokenResponse
from app.services.auth_service import TOKEN_TTL_SECONDS, create_access_token

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/token", response_model=AuthTokenResponse)
def issue_token(payload: AuthTokenRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    """Issue a signed bearer token for a demo customer or admin operator."""
    if payload.role == "customer":
        if not payload.customer_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="customer_id is required when requesting a customer token.",
            )
        customer = db.get(Customer, payload.customer_id)
        if customer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer '{payload.customer_id}' not found.",
            )
        token = create_access_token(role="customer", customer_id=customer.customer_id)
        return AuthTokenResponse(
            access_token=token,
            role="customer",
            customer_id=customer.customer_id,
            expires_in_seconds=TOKEN_TTL_SECONDS,
        )

    token = create_access_token(role="admin", customer_id=None)
    return AuthTokenResponse(
        access_token=token,
        role="admin",
        customer_id=None,
        expires_in_seconds=TOKEN_TTL_SECONDS,
    )
