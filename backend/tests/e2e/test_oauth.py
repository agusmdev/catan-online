"""Sign in with Google, from the button to the session.

The provider is the OpenID server of the suite (openid_server.py). The tests are the
browser: they post the form of the button, answer the provider's page, and follow the
redirects. ``api`` keeps the cookies.
"""

from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qs, parse_qsl, urlsplit

import httpx
import pytest

from tests.e2e.helpers import (
    EXPIRED,
    assert_error,
    deactivate_user,
    email_verification_token,
    login,
    unique_email,
)
from tests.e2e.stack import (
    BACKEND_DIR,
    FRONTEND_URL,
    OAUTH_CALLBACK_URL,
    PATIENCE_S,
    server_environment,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest, RegisteredUser
    from tests.e2e.stack import Database, LiveServer, ServerLogView

CALLBACK = "/auth/oauth/google/callback"


def start(browser: httpx.Client, **form: Any) -> httpx.Response:
    """Press the button, as the app's own pages do."""
    response = browser.post(
        "/auth/oauth/google/start", data=form, headers={"origin": FRONTEND_URL}
    )
    for cookie in browser.cookies.jar:
        # The app thinks that it is behind https, but the tests reach it without.
        cookie.secure = False
    return response


def answer(started: httpx.Response, **person: str) -> dict[str, str]:
    """Answer the provider's page; return what it sends back to the callback."""
    assert started.status_code == 303, started.text
    page = httpx.get(started.headers["location"])
    assert page.status_code == 200, page.text
    url = urlsplit(started.headers["location"])
    consent = {**dict(parse_qsl(url.query)), **person}
    answered = httpx.post(f"{url.scheme}://{url.netloc}/consent", data=consent)
    assert answered.status_code == 302, answered.text
    address, _, query = answered.headers["location"].partition("?")
    assert address == OAUTH_CALLBACK_URL
    return dict(parse_qsl(query))


def finish(browser: httpx.Client, callback: dict[str, str]) -> httpx.Response:
    return browser.get(CALLBACK, params=callback)


def sign_in(
    browser: httpx.Client,
    email: str,
    *,
    form: dict[str, Any] | None = None,
    **more: str,
) -> httpx.Response:
    return finish(browser, answer(start(browser, **(form or {})), email=email, **more))


def result(response: httpx.Response) -> dict[str, str]:
    """Return what a sign-in that worked gives to the frontend."""
    assert response.status_code == 302, response.text
    page, _, fragment = response.headers["location"].partition("#")
    assert page == f"{FRONTEND_URL}/oauth/callback", response.headers["location"]
    return dict(parse_qsl(fragment, keep_blank_values=True))


def assert_refused(response: httpx.Response, error: str) -> None:
    assert response.status_code == 302, response.text
    location = urlsplit(response.headers["location"])
    page = f"{location.scheme}://{location.netloc}{location.path}"
    assert (page, parse_qs(location.query)) == (
        f"{FRONTEND_URL}/oauth/error",
        {"error": [error]},
    )


def count_users(db: Database) -> int:
    return db.fetch_one('SELECT count(*) FROM "user"')[0]


@pytest.fixture
def me(make_client: Callable[..., httpx.Client]) -> Callable[[str], dict[str, Any]]:
    """``me(session)``: the profile that a session opens."""

    def _me(session: str) -> dict[str, Any]:
        response = make_client(session).get("/users/me")
        assert response.status_code == 200, response.text
        return response.json()

    return _me


# --- Which providers there are ------------------------------------------------


def test_the_providers_are_those_with_credentials(
    api: httpx.Client, quick_server: tuple[LiveServer, Database]
) -> None:
    assert api.get("/auth/oauth/providers").json() == {"providers": ["google"]}

    not_set_up, _ = quick_server
    with httpx.Client(base_url=not_set_up.base_url, timeout=PATIENCE_S) as other:
        assert other.get("/auth/oauth/providers").json() == {"providers": []}
        assert_refused(start(other), "unsupported_provider")
        callback = other.get(CALLBACK, params={"code": "abc", "state": "xyz"})
        assert_refused(callback, "unsupported_provider")


def test_unsupported_provider_redirects_to_the_frontend_error_page(
    api: httpx.Client,
) -> None:
    params = {"code": "abc", "state": "xyz"}
    refused = api.get("/auth/oauth/github/callback", params=params)
    assert_refused(refused, "unsupported_provider")
    assert_refused(api.post("/auth/oauth/github/start"), "unsupported_provider")


@pytest.mark.parametrize(
    ("setting", "message"),
    [
        ({"ENVIRONMENT": "production"}, "GOOGLE_TEST_SERVER needs ENVIRONMENT=test"),
        ({"ENVIRONMENT": "local"}, "GOOGLE_TEST_SERVER needs ENVIRONMENT=test"),
        *(
            ({"GOOGLE_TEST_SERVER": address}, "GOOGLE_TEST_SERVER must be http://127")
            for address in (
                "https://openid.example.com",
                "http://openid.example.com\\@127.0.0.1:9900",
                "http://openid.example.com@127.0.0.1:9900",
                "http://127.0.0.1:9900/x",
                "http://127.0.0.1:9900\n",
                "http://127.0.0.1",
            )
        ),
    ],
)
def test_no_server_outside_the_tests_can_use_another_provider(
    database: Database, openid_url: str, setting: dict[str, str], message: str
) -> None:
    env = {
        **server_environment(database.url, openid_url),
        "PASSWORD_HASH_COST": "standard",
        **setting,
    }

    # What the server does first when it starts.
    done = subprocess.run(
        [sys.executable, "-c", "import app.core.config"],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert done.returncode != 0
    assert message in done.stderr


# --- A sign-in that works -------------------------------------------------------


def test_a_new_person_gets_an_account_and_comes_back_to_it(
    api: httpx.Client,
    me: Callable[[str], dict[str, Any]],
    server_log: ServerLogView,
) -> None:
    email = unique_email("Google")
    form = {"redirect": "/sala/unirse?codigo=ABC"}

    first = result(sign_in(api, email, form=form, name="François O'Neill"))

    assert first["redirect"] == "/sala/unirse?codigo=ABC"
    profile = me(first["session"])
    assert profile["email"] == email.lower()
    assert profile["display_name"] == "Francois ONeill"
    assert (profile["is_guest"], profile["is_email_verified"]) == (False, True)

    second = result(sign_in(api, email))
    assert second["session"] != first["session"]
    assert second["redirect"] == ""
    assert me(second["session"])["id"] == profile["id"]
    for session in (first["session"], second["session"]):
        assert session not in server_log.text()


def test_a_name_that_nobody_may_have_is_replaced(
    api: httpx.Client, me: Callable[[str], dict[str, Any]]
) -> None:
    for name in ("Hijo de Puta", "Soporte Oficial"):
        signed_in = result(sign_in(api, unique_email(), name=name))
        assert me(signed_in["session"])["display_name"].startswith("Jugador ")


def test_the_account_stays_with_the_person_when_an_email_changes(
    api: httpx.Client,
    make_client: Callable[..., httpx.Client],
    me: Callable[[str], dict[str, Any]],
) -> None:
    session = result(sign_in(api, unique_email(), sub="ada"))["session"]
    user = make_client(session)
    changed = user.put("/users/me/email", json={"email": unique_email()})
    assert changed.status_code == 200

    again = result(sign_in(api, unique_email("other"), sub="ada"))

    assert me(again["session"])["id"] == changed.json()["id"]


def test_the_request_to_the_provider_and_the_cookie_are_strict(
    api: httpx.Client,
) -> None:
    responses = [start(api), start(api)]

    queries = [
        dict(parse_qsl(urlsplit(response.headers["location"]).query))
        for response in responses
    ]
    assert queries[0]["code_challenge_method"] == "S256"
    for secret in ("state", "nonce", "code_challenge"):
        assert len(queries[0][secret]) >= 43
        assert queries[0][secret] != queries[1][secret]
    cookie = responses[0].headers["set-cookie"]
    assert {part.strip().lower() for part in cookie.split(";")[1:]} == {
        "httponly",
        "max-age=600",
        f"path={CALLBACK}",
        "samesite=lax",
        "secure",
    }
    assert queries[0]["state"] not in cookie
    # Two tabs: each has a cookie of its own.
    assert cookie.split("=")[0] != responses[1].headers["set-cookie"].split("=")[0]


@pytest.mark.parametrize(
    "address",
    [
        "https://evil.example",
        "//evil.example",
        "/\\evil.example",
        "/\t/evil.example",
        "home",
    ],
)
def test_the_way_back_is_only_to_our_own_pages(api: httpx.Client, address: str) -> None:
    signed_in = sign_in(api, unique_email(), form={"redirect": address})

    assert result(signed_in)["redirect"] == ""


# --- The callback is only for the browser that started ----------------------------


def test_a_callback_without_a_sign_in_of_this_browser_is_refused(
    api: httpx.Client, make_client: Callable[..., httpx.Client], db: Database
) -> None:
    callback = answer(start(api), email=unique_email())
    victim = make_client()
    start(victim)

    # Somebody sends their own callback to another person, with or without the state.
    assert_refused(finish(victim, callback), "sign_in_expired")
    without_state = {"code": callback["code"]}
    assert_refused(finish(api, without_state), "sign_in_expired")
    wrong = {**callback, "state": callback["state"][::-1]}
    assert_refused(finish(api, wrong), "sign_in_expired")
    assert count_users(db) == 0

    # None of that used it up for its owner.
    assert result(finish(api, callback))["session"]


def test_a_callback_works_once(api: httpx.Client, server: LiveServer) -> None:
    started = start(api)
    callback = answer(started, email=unique_email())
    cookie = started.headers["set-cookie"].split(";")[0]

    # The same request four times at once, each with the cookie.
    def send(_: int) -> httpx.Response:
        url = f"{server.base_url}{CALLBACK}"
        return httpx.get(url, params=callback, headers={"cookie": cookie})

    with ThreadPoolExecutor(4) as pool:
        responses = list(pool.map(send, range(4)))

    worked = [r for r in responses if "#session=" in r.headers["location"]]
    assert len(worked) == 1
    for response in responses:
        if response not in worked:
            assert_refused(response, "sign_in_expired")


def test_the_page_that_started_gets_its_ticket_back(api: httpx.Client) -> None:
    mine = result(sign_in(api, unique_email(), form={"ticket": "made-up-4711"}))
    without = result(sign_in(api, unique_email()))

    assert (mine["ticket"], without["ticket"]) == ("made-up-4711", "")


def test_a_sign_in_ends_after_ten_minutes(api: httpx.Client, db: Database) -> None:
    callback = answer(start(api), email=unique_email())
    db.execute("UPDATE oauth_attempt SET expires_at = %s", (EXPIRED,))

    assert_refused(finish(api, callback), "sign_in_expired")

    start(api)  # clears what expired
    assert db.fetch_one("SELECT count(*) FROM oauth_attempt") == (1,)


@pytest.mark.parametrize("origin", [None, "https://evil.example", "null"])
def test_another_site_cannot_start_a_sign_in(
    api: httpx.Client, db: Database, origin: str | None
) -> None:
    headers = {"origin": origin} if origin else {}

    response = api.post("/auth/oauth/google/start", headers=headers)

    assert_refused(response, "sign_in_expired")
    assert db.fetch_one("SELECT count(*) FROM oauth_attempt") == (0,)


# --- What the provider says ---------------------------------------------------------


@pytest.mark.parametrize(
    ("flaw", "cause"),
    [
        ({"outage": "yes"}, "RemoteProtocolError"),
        ({"sign": "stranger"}, "InvalidSignatureError"),
        ({"sign": "none"}, "InvalidAlgorithmError"),
        ({"claims": {"iss": "https://evil.example"}}, "InvalidIssuerError"),
        ({"claims": {"aud": "another-app"}}, "InvalidAudienceError"),
        (
            {"claims": {"aud": ["e2e-client-id", "another-app"]}},
            "InvalidAudienceError",
        ),
        ({"claims": {"azp": "another-app"}}, "InvalidTokenError"),
        ({"claims": {"exp": 1_700_000_000}}, "ExpiredSignatureError"),
        ({"claims": {"nonce": "of-another-sign-in"}}, "InvalidTokenError"),
        ({"claims": {"nonce": None}}, "MissingRequiredClaimError"),
        ({"claims": {"email": None}}, "ValidationError"),
    ],
    ids=str,
)
def test_an_answer_that_is_not_right_signs_nobody_in(
    api: httpx.Client,
    db: Database,
    server_log: ServerLogView,
    flaw: dict[str, Any],
    cause: str,
) -> None:
    fields = {k: v if isinstance(v, str) else json.dumps(v) for k, v in flaw.items()}

    response = sign_in(api, unique_email(), **fields)

    assert_refused(response, "provider_error")
    assert count_users(db) == 0
    assert server_log.wide_event_for(response)["custom"] == {
        "sign_in_failure": "provider_error",
        "provider_failure": cause,
    }


def test_a_code_that_the_provider_rejects_signs_nobody_in(
    api: httpx.Client, db: Database
) -> None:
    callback = answer(start(api), email=unique_email())

    assert_refused(finish(api, {**callback, "code": "stolen"}), "provider_error")
    assert count_users(db) == 0


@pytest.mark.parametrize("verified", [False, None, "true"])
def test_an_email_that_the_provider_did_not_verify_is_refused(
    api: httpx.Client, db: Database, verified: Any
) -> None:
    claims = json.dumps({"email_verified": verified})

    response = sign_in(api, unique_email(), claims=claims)

    # A text in place of a boolean is not an answer of Google.
    wrong_type = isinstance(verified, str)
    error = "provider_error" if wrong_type else "provider_email_unverified"
    assert_refused(response, error)
    assert count_users(db) == 0


def test_provider_error_redirects_to_the_frontend_error_page(
    api: httpx.Client,
) -> None:
    # The person cancels at the provider: no code, an error.
    cancelled = answer(start(api), email="", answer="no")

    assert_refused(finish(api, cancelled), "access_denied")


def test_callback_without_code_redirects_to_the_frontend_error_page(
    api: httpx.Client,
) -> None:
    assert_refused(api.get(CALLBACK), "missing_code")


def test_provider_error_value_is_url_encoded(api: httpx.Client) -> None:
    response = api.get(CALLBACK, params={"error": "bad&next=http://evil"})

    assert_refused(response, "bad&next=http://evil")


# --- Accounts that exist ---------------------------------------------------------------


def test_an_account_with_an_unverified_email_is_never_opened_or_changed(
    api: httpx.Client, register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    # Anyone could have registered this address.
    owner = register_user()

    assert_refused(sign_in(api, owner.email), "email_has_account")

    assert owner.client.get("/users/me").json()["is_email_verified"] is False
    assert login(api, owner.email, owner.password).status_code == 200
    assert db.fetch_one("SELECT count(*) FROM oauth_identity") == (0,)


def test_an_account_with_a_verified_email_opens_and_keeps_its_password(
    api: httpx.Client,
    register_user: Callable[..., RegisteredUser],
    me: Callable[[str], dict[str, Any]],
    db: Database,
) -> None:
    owner = register_user()
    owner.client.post("/auth/email/verify")
    token = email_verification_token(db, owner.id)
    assert api.post("/auth/email/verify/confirm", json={"token": token}).is_success

    signed_in = result(sign_in(api, owner.email.upper(), name="Another Name"))

    profile = me(signed_in["session"])
    assert (profile["id"], profile["display_name"]) == (owner.id, owner.display_name)
    assert login(api, owner.email, owner.password).status_code == 200
    assert owner.client.get("/users/me").status_code == 200


def test_an_address_given_to_somebody_else_does_not_open_the_old_account(
    api: httpx.Client,
) -> None:
    email = unique_email()
    result(sign_in(api, email, sub="first-owner"))

    assert_refused(sign_in(api, email, sub="second-owner"), "email_has_account")


def test_a_deactivated_user_cannot_sign_in(
    api: httpx.Client, me: Callable[[str], dict[str, Any]], db: Database
) -> None:
    email = unique_email()
    user = me(result(sign_in(api, email))["session"])
    deactivate_user(db, user["id"])

    assert_refused(sign_in(api, email), "inactive_user")


# --- Guests ----------------------------------------------------------------------------


@pytest.mark.parametrize("keep_guest", [True, False])
def test_a_guest_who_signs_in_keeps_the_account_and_its_games(
    api: httpx.Client,
    new_guest: Callable[..., Guest],
    me: Callable[[str], dict[str, Any]],
    keep_guest: bool,
) -> None:
    guest = new_guest("Íñigo")
    before = guest.client.get("/users/me").json()
    email = unique_email()
    form = {"session": guest.session_id, "keep_guest": keep_guest}

    signed_in = result(sign_in(api, email, form=form, name="Name At Google"))

    after = me(signed_in["session"])
    for field in ("id", "display_name", "avatar"):
        assert after[field] == before[field]
    assert (after["email"], after["is_guest"]) == (email, False)
    assert after["is_email_verified"] is True
    # A new session replaced the guest's, as with an email and a password.
    assert_error(guest.client.get("/users/me"), 401, "invalid_session")


def test_a_guest_who_wants_to_keep_the_games_is_not_moved_to_another_account(
    api: httpx.Client,
    new_guest: Callable[..., Guest],
    me: Callable[[str], dict[str, Any]],
) -> None:
    email = unique_email()
    account = me(result(sign_in(api, email))["session"])
    guest = new_guest()
    form = {"session": guest.session_id, "keep_guest": True}

    assert_refused(sign_in(api, email, form=form), "provider_has_account")
    assert guest.client.get("/users/me").json()["is_guest"] is True

    # The sign-in page warns first, and then opens the other account.
    moved = result(sign_in(api, email, form={**form, "keep_guest": False}))
    assert me(moved["session"])["id"] == account["id"]
    assert guest.client.get("/users/me").json()["is_guest"] is True


def test_a_guest_who_registered_meanwhile_is_not_changed(
    api: httpx.Client, new_guest: Callable[..., Guest], db: Database
) -> None:
    guest = new_guest()
    callback = answer(start(api, session=guest.session_id), email=unique_email())
    account = {"email": unique_email(), "raw_password": "correct-horse-battery"}
    assert guest.client.post("/auth/guest/register", json=account).is_success

    assert_refused(finish(api, callback), "already_registered")

    stored = db.fetch_one('SELECT email FROM "user" WHERE id = %s', (guest.id,))
    assert stored == (account["email"],)


def test_a_session_that_ended_does_not_stop_a_sign_in(
    api: httpx.Client, me: Callable[[str], dict[str, Any]]
) -> None:
    email = unique_email()

    signed_in = sign_in(api, email, form={"session": "s_ended", "keep_guest": True})

    assert me(result(signed_in)["session"])["email"] == email


# --- Changes of an account without a password ----------------------------------


def test_only_a_new_sign_in_confirms_changes_of_an_account_without_a_password(
    api: httpx.Client, make_client: Callable[..., httpx.Client], db: Database
) -> None:
    email = unique_email()
    stolen = make_client(result(sign_in(api, email))["session"])
    assert stolen.get("/users/me").json()["has_password"] is False
    db.execute("UPDATE session SET created_at = now() - interval '11 minutes'")

    refused = [
        stolen.put("/users/me/email", json={"email": unique_email()}),
        stolen.put("/users/me/email", json={"email": unique_email(), "password": "x"}),
        stolen.delete("/users/me"),
    ]
    for response in refused:
        assert_error(response, 403, "confirmation_required")
    no_password = {"password": "guess-one", "new_password": "of-the-thief"}
    wrong = stolen.put("/users/me/password", json=no_password)
    assert_error(wrong, 403, "confirmation_required")
    assert stolen.get("/users/me").json()["email"] == email

    fresh = make_client(result(sign_in(api, email))["session"])
    new_email = unique_email()
    changed = fresh.put("/users/me/email", json={"email": new_email})
    assert (changed.status_code, changed.json()["email"]) == (200, new_email)
    assert_error(stolen.get("/users/me"), 401, "invalid_session")
    assert fresh.delete("/users/me").status_code == 204
