import base64
import hashlib
import hmac
import json
import time
import uuid

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jwt import PyJWKClient
from jwt.algorithms import ECAlgorithm

from app.api.auth import CurrentClaims
from app.infrastructure import security
from app.infrastructure.config import get_settings
from app.infrastructure.security import (
    SigningKeysUnavailableError,
    TokenVerificationError,
    verify_access_token,
)

KID = "test-key"
SIGNING_KEY = ec.generate_private_key(ec.SECP256R1())
OTHER_KEY = ec.generate_private_key(ec.SECP256R1())


def public_jwks(private_key: ec.EllipticCurvePrivateKey, kid: str) -> dict:
    jwk = ECAlgorithm.to_jwk(private_key.public_key(), as_dict=True)
    return {"keys": [{**jwk, "kid": kid, "alg": "ES256", "use": "sig"}]}


class StaticJWKClient(PyJWKClient):
    def __init__(self, jwks: dict | None) -> None:
        super().__init__("https://test.invalid/jwks.json", cache_keys=False)
        self._jwks = jwks

    def fetch_data(self) -> dict:
        if self._jwks is None:
            raise jwt.PyJWKClientConnectionError("JWKS endpoint unreachable")
        return self._jwks


@pytest.fixture(autouse=True)
def jwks_client(monkeypatch: pytest.MonkeyPatch) -> None:
    get_settings.cache_clear()
    client = StaticJWKClient(public_jwks(SIGNING_KEY, KID))
    monkeypatch.setattr(security, "get_jwks_client", lambda: client)


def valid_claims(**overrides) -> dict:
    now = int(time.time())
    claims = {
        "sub": str(uuid.uuid4()),
        "email": "user@example.test",
        "aud": "authenticated",
        "iss": get_settings().supabase_jwt_issuer,
        "iat": now,
        "exp": now + 3600,
    }
    claims.update(overrides)
    return {key: value for key, value in claims.items() if value is not None}


def make_token(
    claims: dict | None = None, key=SIGNING_KEY, kid: str | None = KID
) -> str:
    headers = {"kid": kid} if kid is not None else {}
    return jwt.encode(claims or valid_claims(), key, algorithm="ES256", headers=headers)


def test_valid_token_returns_claims():
    claims = valid_claims()
    result = verify_access_token(make_token(claims))
    assert result.user_id == uuid.UUID(claims["sub"])
    assert result.email == "user@example.test"


def test_email_is_optional():
    assert verify_access_token(make_token(valid_claims(email=None))).email is None


def test_expiry_within_clock_skew_is_accepted():
    now = int(time.time())
    verify_access_token(make_token(valid_claims(iat=now - 60, exp=now - 5)))


@pytest.mark.parametrize(
    ("description", "token"),
    [
        ("malformed", "not-a-token"),
        (
            "expired",
            make_token(
                valid_claims(iat=int(time.time()) - 7200, exp=int(time.time()) - 3600)
            ),
        ),
        (
            "wrong issuer",
            make_token(valid_claims(iss="https://other-project.supabase.co/auth/v1")),
        ),
        ("wrong audience", make_token(valid_claims(aud="service_role"))),
        ("signed with another key", make_token(key=OTHER_KEY)),
        ("unknown signing key", make_token(kid="unknown-key")),
        ("missing kid header", make_token(kid=None)),
    ],
)
def test_rejected_tokens(description: str, token: str):
    with pytest.raises(TokenVerificationError):
        verify_access_token(token)


@pytest.mark.parametrize("claim", ["exp", "iat", "iss", "aud", "sub"])
def test_missing_required_claim_is_rejected(claim: str):
    with pytest.raises(TokenVerificationError):
        verify_access_token(make_token(valid_claims(**{claim: None})))


@pytest.mark.parametrize("subject", ["not-a-uuid", "", "123"])
def test_non_uuid_subject_is_rejected(subject: str):
    with pytest.raises(TokenVerificationError):
        verify_access_token(make_token(valid_claims(sub=subject)))


def test_tampered_payload_is_rejected():
    header, _, signature = make_token().split(".")
    forged = valid_claims(sub=str(uuid.uuid4()))
    payload = (
        base64.urlsafe_b64encode(json.dumps(forged).encode()).rstrip(b"=").decode()
    )
    with pytest.raises(TokenVerificationError):
        verify_access_token(f"{header}.{payload}.{signature}")


def test_unsigned_token_is_rejected():
    token = jwt.encode(valid_claims(), None, algorithm="none", headers={"kid": KID})
    with pytest.raises(TokenVerificationError):
        verify_access_token(token)


def test_hmac_token_using_public_key_as_secret_is_rejected():
    public_pem = SIGNING_KEY.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    header = base64.urlsafe_b64encode(
        json.dumps({"alg": "HS256", "typ": "JWT", "kid": KID}).encode()
    ).rstrip(b"=")
    payload = base64.urlsafe_b64encode(json.dumps(valid_claims()).encode()).rstrip(b"=")
    signature = base64.urlsafe_b64encode(
        hmac.new(public_pem, header + b"." + payload, hashlib.sha256).digest()
    ).rstrip(b"=")
    with pytest.raises(TokenVerificationError):
        verify_access_token(b".".join([header, payload, signature]).decode())


def test_unreachable_jwks_raises_unavailable(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(security, "get_jwks_client", lambda: StaticJWKClient(None))
    with pytest.raises(SigningKeysUnavailableError):
        verify_access_token(make_token())


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()

    @app.get("/claims")
    def read_claims(claims: CurrentClaims) -> dict:
        return {"user_id": str(claims.user_id)}

    return TestClient(app)


def test_http_valid_token(client: TestClient):
    claims = valid_claims()
    response = client.get(
        "/claims", headers={"Authorization": f"Bearer {make_token(claims)}"}
    )
    assert response.status_code == 200
    assert response.json() == {"user_id": claims["sub"]}


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Basic abc"}, {"Authorization": "Bearer not-a-token"}],
)
def test_http_unauthenticated_requests_get_401(client: TestClient, headers: dict):
    response = client.get("/claims", headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_http_unreachable_jwks_returns_503(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(security, "get_jwks_client", lambda: StaticJWKClient(None))
    response = client.get(
        "/claims", headers={"Authorization": f"Bearer {make_token()}"}
    )
    assert response.status_code == 503
