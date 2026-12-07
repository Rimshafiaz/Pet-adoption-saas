import logging
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.infrastructure.security import (
    SigningKeysUnavailableError,
    TokenClaims,
    TokenVerificationError,
    verify_access_token,
)

logger = logging.getLogger(__name__)

bearer_scheme = HTTPBearer(auto_error=False)

UNAUTHENTICATED_HEADERS = {"WWW-Authenticate": "Bearer"}


def get_token_claims(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> TokenClaims:
    if credentials is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Not authenticated",
            headers=UNAUTHENTICATED_HEADERS,
        )
    try:
        return verify_access_token(credentials.credentials)
    except TokenVerificationError as exc:
        logger.info("Rejected access token: %s", exc)
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Invalid or expired token",
            headers=UNAUTHENTICATED_HEADERS,
        ) from exc
    except SigningKeysUnavailableError as exc:
        logger.error("Could not load Supabase signing keys: %s", exc.__cause__)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Authentication service unavailable",
        ) from exc


CurrentClaims = Annotated[TokenClaims, Depends(get_token_claims)]
