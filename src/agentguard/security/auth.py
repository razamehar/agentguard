import os

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from dotenv import load_dotenv

load_dotenv()


KEYCLOAK_SERVER_URL = os.getenv(
    "KEYCLOAK_SERVER_URL", "http://localhost:8080"
).rstrip("/")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "agentguard")
KEYCLOAK_API_AUDIENCE = os.getenv(
    "KEYCLOAK_API_AUDIENCE", "agentguard-api"
)
KEYCLOAK_APP_CLIENT_ID = os.getenv(
    "KEYCLOAK_CLIENT_ID", "agentguard-app"
)

ISSUER = f"{KEYCLOAK_SERVER_URL}/realms/{KEYCLOAK_REALM}"
JWKS_URL = f"{ISSUER}/protocol/openid-connect/certs"

jwks_client = PyJWKClient(JWKS_URL)
bearer_scheme = HTTPBearer()


def require_auth(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
):
    token = credentials.credentials

    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)

        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=KEYCLOAK_API_AUDIENCE,
            issuer=ISSUER,
        )

        if claims.get("azp") != KEYCLOAK_APP_CLIENT_ID:
            raise HTTPException(
                status_code=401,
                detail="Invalid token client.",
            )

        return claims

    except jwt.PyJWTError as exc:
        print(f"JWT validation failed: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token.",
        )