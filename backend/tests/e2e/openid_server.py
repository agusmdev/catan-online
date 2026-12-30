"""A small OpenID provider: what Google is to the app, on this machine.

It is a real HTTP server in its own process, with its own RSA key. It implements the
authorization code flow with PKCE strictly: a wrong client, redirect address, code or
verifier is refused, and a code works once. Both test suites run it.

    python -m tests.e2e.openid_server --client-id ID --client-secret SECRET \\
        --redirect-uri URI [--port N]

It prints its address when it listens. The person chooses who they are on the page of
/authorize. A test can post more fields with that form, to make this provider fail:

``claims``   JSON that replaces claims of the ID token; null removes one
``sign``     ``stranger``: with a key that is not published; ``none``: not at all
``outage``   the connection breaks when the app asks for the token
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import os
import secrets
import sys
import threading
import time
from http.server import (  # noqa: TID251  # the one server of the tests: see guards.py
    BaseHTTPRequestHandler,
    ThreadingHTTPServer,
)
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

KEY_ID = "openid-server-key"
PAGE = """<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>OpenID</title>
<form method="post" action="/consent">{hidden}
<p><label>Email <input name="email" type="email"></label></p>
<p><label>Name <input name="name"></label></p>
<button name="answer" value="yes">Continue</button>
<button name="answer" value="no">Cancel</button></form></html>"""


def _new_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


class Provider:
    """What the server knows: its client, its key, and the codes it gave out."""

    def __init__(self, client_id: str, client_secret: str, redirect_uri: str) -> None:
        self.client = (client_id, client_secret)
        self.redirect_uri = redirect_uri
        self.url = ""
        self.key = _new_key()
        self.codes: dict[str, dict[str, str]] = {}

    def problem_with(self, request: dict[str, str]) -> str | None:
        """Why this is not a request to sign in that the client may make."""
        expected = {
            "client_id": self.client[0],
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "code_challenge_method": "S256",
        }
        for name, value in expected.items():
            if request.get(name) != value:
                return f"wrong {name}"
        for name in ("state", "nonce", "code_challenge"):
            if len(request.get(name, "")) < 32:
                return f"{name} is missing or easy to guess"
        if not {"openid", "email"} <= set(request.get("scope", "").split()):
            return "the scope needs openid and email"
        return None

    def public_keys(self) -> dict[str, Any]:
        algorithm = jwt.algorithms.RSAAlgorithm
        published = algorithm.to_jwk(self.key.public_key(), as_dict=True)
        return {"keys": [{**published, "kid": KEY_ID, "use": "sig", "alg": "RS256"}]}

    def answer(self, consent: dict[str, str]) -> str:
        """Return where the browser goes after the person answered."""
        result = {"error": "access_denied"}
        if consent.get("answer") != "no":
            code = secrets.token_urlsafe(32)
            self.codes[code] = consent
            result = {"code": code}
        query = urlencode({**result, "state": consent["state"]})
        return f"{self.redirect_uri}?{query}"

    def token(self, request: dict[str, str]) -> dict[str, Any] | None:
        """Exchange a code for tokens; None if anything about it is wrong."""
        consent = self.codes.pop(request.get("code", ""), None)
        verifier = request.get("code_verifier", "").encode()
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier).digest())
        if (
            consent is None
            or request.get("grant_type") != "authorization_code"
            or (request.get("client_id"), request.get("client_secret")) != self.client
            or request.get("redirect_uri") != self.redirect_uri
            or challenge.rstrip(b"=").decode() != consent["code_challenge"]
        ):
            return None
        if consent.get("outage"):
            raise ConnectionAbortedError
        now = int(time.time())
        claims = {
            "iss": self.url,
            "aud": self.client[0],
            "azp": self.client[0],
            "sub": consent.get("sub") or f"id-of-{consent['email']}",
            "email": consent["email"],
            "email_verified": True,
            "name": consent.get("name"),
            "nonce": consent["nonce"],
            "iat": now,
            "exp": now + 3600,
            **json.loads(consent.get("claims", "{}")),
        }
        claims = {name: value for name, value in claims.items() if value is not None}
        return {
            "access_token": secrets.token_urlsafe(32),
            "token_type": "Bearer",
            "expires_in": 3600,
            "id_token": self._signed(claims, consent.get("sign", "")),
        }

    def _signed(self, claims: dict[str, Any], how: str) -> str:
        headers = {"kid": KEY_ID}
        if how == "none":
            return jwt.encode(claims, None, algorithm="none", headers=headers)
        key = _new_key() if how == "stranger" else self.key
        return jwt.encode(claims, key, algorithm="RS256", headers=headers)


class Handler(BaseHTTPRequestHandler):
    provider: Provider

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        if url.path == "/keys":
            self._reply_json(200, self.provider.public_keys())
        elif url.path == "/authorize":
            request = dict(parse_qsl(url.query))
            if problem := self.provider.problem_with(request):
                self._reply(400, problem, "text/plain")
                return
            hidden = "".join(
                f'<input type="hidden" name="{html.escape(name)}" value="{html.escape(value)}">'
                for name, value in request.items()
            )
            self._reply(200, PAGE.format(hidden=hidden), "text/html")
        else:
            self._reply(404, "not found", "text/plain")

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        form = dict(parse_qsl(self.rfile.read(length).decode()))
        if self.path == "/consent":
            if problem := self.provider.problem_with(form):
                self._reply(400, problem, "text/plain")
                return
            self.send_response(302)
            self.send_header("Location", self.provider.answer(form))
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif self.path == "/token":
            try:
                tokens = self.provider.token(form)
            except ConnectionAbortedError:
                self.close_connection = True
                return
            if tokens is None:
                self._reply_json(400, {"error": "invalid_grant"})
            else:
                self._reply_json(200, tokens)
        else:
            self._reply(404, "not found", "text/plain")

    def _reply_json(self, status: int, body: dict[str, Any]) -> None:
        self._reply(status, json.dumps(body), "application/json")

    def _reply(self, status: int, body: str, content_type: str) -> None:
        content = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args: Any) -> None:
        """Say nothing: a failed test shows the app's own log."""


def _stop_at_end_of_input() -> None:
    # The test process holds the other end: it closes however that process ends.
    sys.stdin.buffer.read()
    os._exit(0)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--client-secret", required=True)
    parser.add_argument("--redirect-uri", required=True)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--until-eof", action="store_true")
    options = parser.parse_args()
    if options.until_eof:
        threading.Thread(target=_stop_at_end_of_input, daemon=True).start()
    provider = Provider(options.client_id, options.client_secret, options.redirect_uri)
    Handler.provider = provider
    server = ThreadingHTTPServer(("127.0.0.1", options.port), Handler)
    provider.url = f"http://127.0.0.1:{server.server_port}"
    print(provider.url, flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
