
import os
import secrets
from urllib.parse import urlencode

from authlib.integrations.requests_client import OAuth2Session
from dotenv import load_dotenv
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

load_dotenv()

SERVER_URL = os.getenv("KEYCLOAK_SERVER_URL", "http://localhost:8080").rstrip("/")
REALM = os.getenv("KEYCLOAK_REALM", "agentguard")
CLIENT_ID = os.getenv("KEYCLOAK_CLIENT_ID", "agentguard-app")
CLIENT_SECRET = os.getenv("KEYCLOAK_CLIENT_SECRET")

REDIRECT_URI = "http://localhost:8501/"
POST_LOGOUT_REDIRECT_URI = "http://localhost:8501/"

ISSUER = f"{SERVER_URL}/realms/{REALM}"

AUTHORIZATION_ENDPOINT = f"{ISSUER}/protocol/openid-connect/auth"
TOKEN_ENDPOINT = f"{ISSUER}/protocol/openid-connect/token"
LOGOUT_ENDPOINT = f"{ISSUER}/protocol/openid-connect/logout"

state_serializer = URLSafeTimedSerializer(
    CLIENT_SECRET,
    salt="agentguard-oauth-state",
)


def validate_state(state):
    if not state:
        return False

    try:
        state_serializer.loads(state, max_age=600)
        return True
    except (BadSignature, SignatureExpired):
        return False


def create_oauth_session(state=None):
    if not CLIENT_SECRET:
        raise RuntimeError("KEYCLOAK_CLIENT_SECRET is not configured.")

    return OAuth2Session(
        CLIENT_ID,
        CLIENT_SECRET,
        scope="openid profile email",
        redirect_uri=REDIRECT_URI,
        state=state,
    )


def get_login_url():
    state = state_serializer.dumps(secrets.token_urlsafe(32))
    oauth = create_oauth_session(state=state)

    authorization_url, _ = oauth.create_authorization_url(
        AUTHORIZATION_ENDPOINT,
        state=state,
    )

    return authorization_url, state


def exchange_code(code, state):
    oauth = create_oauth_session(state=state)

    return oauth.fetch_token(
        TOKEN_ENDPOINT,
        code=code,
        state=state,
    )


def get_logout_url(id_token):
    if not id_token:
        raise ValueError("ID token is required for Keycloak logout.")

    params = {
        "client_id": CLIENT_ID,
        "id_token_hint": id_token,
        "post_logout_redirect_uri": POST_LOGOUT_REDIRECT_URI,
    }

    return f"{LOGOUT_ENDPOINT}?{urlencode(params)}"