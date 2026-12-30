"""Google as an OpenID provider: its addresses, and what it says of a person.

The sign-in is the authorization code flow with PKCE, a state and a nonce
(OpenID Connect Core 1.0, section 3.1). Who starts one and what happens with the
person is in oauth_service.py.
"""

import base64
import hashlib
import hmac
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import httpx
import jwt
from pydantic import BaseModel, StrictBool

from app.core.config import settings
from app.user.auth.exceptions import OAuthProviderError
from app.user.schemas import NormalizedEmail

_TIMEOUT_SECONDS = 10
# How far the provider's clock may be from ours.
_CLOCK_LEEWAY_SECONDS = 30


class ProviderIdentity(BaseModel):
    """The claims of a checked ID token that the app uses."""

    # The provider's own id of the person. The email of a person can change.
    sub: str
    email: NormalizedEmail
    email_verified: StrictBool = False
    name: str | None = None


@dataclass(frozen=True)
class OpenIdProvider:
    client_id: str
    client_secret: str
    redirect_uri: str
    issuers: tuple[str, ...]
    authorize_url: str
    token_url: str
    keys_url: str

    @property
    def is_set_up(self) -> bool:
        return bool(self.client_id and self.client_secret)

    def sign_in_url(self, *, state: str, nonce: str, code_verifier: str) -> str:
        """Return the address at the provider where the person signs in."""
        digest = hashlib.sha256(code_verifier.encode()).digest()
        query = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "nonce": nonce,
            "code_challenge": base64.urlsafe_b64encode(digest).rstrip(b"=").decode(),
            "code_challenge_method": "S256",
            # People share computers: never pick the account without asking.
            "prompt": "select_account",
        }
        return f"{self.authorize_url}?{urlencode(query)}"

    async def identify(
        self, *, code: str, code_verifier: str, nonce: str
    ) -> ProviderIdentity:
        """Exchange the code of a callback for the person who signed in."""
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT_SECONDS) as client:
                tokens = await client.post(
                    self.token_url,
                    data={
                        "grant_type": "authorization_code",
                        "code": code,
                        "code_verifier": code_verifier,
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "redirect_uri": self.redirect_uri,
                    },
                )
                tokens.raise_for_status()
                keys = await client.get(self.keys_url)
                keys.raise_for_status()
            claims = self._check(tokens.json()["id_token"], keys.json(), nonce)
            return ProviderIdentity.model_validate(claims)
        except (
            httpx.HTTPError,
            jwt.PyJWTError,
            LookupError,
            TypeError,
            ValueError,  # bad JSON, and pydantic's ValidationError
        ) as err:
            raise OAuthProviderError() from err

    def _check(
        self, id_token: str, keys: dict[str, Any], nonce: str
    ) -> Mapping[str, Any]:
        """Return the claims of an ID token that is genuine, for us and for now."""
        key = jwt.PyJWKSet.from_dict(keys)[jwt.get_unverified_header(id_token)["kid"]]
        claims = jwt.decode(
            id_token,
            key,
            # Not the algorithm that the token names: it could name a weak one.
            algorithms=["RS256"],
            audience=self.client_id,
            issuer=self.issuers,
            leeway=_CLOCK_LEEWAY_SECONDS,
            options={
                "require": ["iss", "aud", "exp", "iat", "sub", "nonce"],
                # One audience: a token that others may use too is refused.
                "strict_aud": True,
            },
        )
        if not hmac.compare_digest(str(claims["nonce"]).encode(), nonce.encode()):
            raise jwt.InvalidTokenError("The ID token is of another sign-in")
        if claims.get("azp", self.client_id) != self.client_id:
            raise jwt.InvalidTokenError("The ID token was made for another client")
        return claims


def _google() -> OpenIdProvider:
    credentials = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "client_secret": settings.GOOGLE_CLIENT_SECRET,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
    }
    if server := settings.GOOGLE_TEST_SERVER:
        # Settings refuses this one unless ENVIRONMENT=test.
        return OpenIdProvider(
            **credentials,
            issuers=(server,),
            authorize_url=f"{server}/authorize",
            token_url=f"{server}/token",
            keys_url=f"{server}/keys",
        )
    # https://accounts.google.com/.well-known/openid-configuration
    return OpenIdProvider(
        **credentials,
        issuers=("https://accounts.google.com", "accounts.google.com"),
        authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
        token_url="https://oauth2.googleapis.com/token",
        keys_url="https://www.googleapis.com/oauth2/v3/certs",
    )


_PROVIDERS = {"google": _google()}

# Only those with credentials: for the others the app has no button and no sign-in.
PROVIDERS = {name: one for name, one in _PROVIDERS.items() if one.is_set_up}
