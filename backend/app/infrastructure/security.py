import uuid
from dataclasses import dataclass
from functools import lru_cache

import jwt
from jwt import PyJWKClient

from app.infrastructure.config import get_settings

ALLOWED_ALGORITHMS = ["ES256"]
EXPECTED_AUDIENCE = "authenticated"
REQUIRED_CLAIMS = ["exp", "iat", "iss", "aud", "sub"]
CLOCK_SKEW_SECONDS = 10


class TokenVerificationError(Exception):
    pass


class SigningKeysUnavailableError(Exception):
    pass


@dataclass(frozen=True)
class TokenClaims:
    user_id: uuid.UUID
    email: str | None


@lru_cache
def get_jwks_client() -> PyJWKClient:
    return PyJWKClient(
        get_settings().supabase_jwks_url,
        cache_keys=False,
        lifespan=600,
        timeout=5,
    )


def verify_access_token(token: str) -> TokenClaims:
    try:
        signing_key = get_jwks_client().get_signing_key_from_jwt(token)
    except (jwt.PyJWKClientConnectionError, jwt.PyJWKSetError) as exc:
        raise SigningKeysUnavailableError from exc
    except (jwt.PyJWKClientError, jwt.DecodeError) as exc:
        raise TokenVerificationError("Unknown signing key or malformed token") from exc

    try:
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=ALLOWED_ALGORITHMS,
            audience=EXPECTED_AUDIENCE,
            issuer=get_settings().supabase_jwt_issuer,
            leeway=CLOCK_SKEW_SECONDS,
            options={"require": REQUIRED_CLAIMS},
        )
    except jwt.InvalidTokenError as exc:
        raise TokenVerificationError(str(exc)) from exc

    try:
        user_id = uuid.UUID(payload["sub"])
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise TokenVerificationError("Subject is not a valid UUID") from exc

    email = payload.get("email")
    return TokenClaims(user_id=user_id, email=email if isinstance(email, str) else None)
