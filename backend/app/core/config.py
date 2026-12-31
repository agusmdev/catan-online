"""Configuration to use in the app"""

import ipaddress
import re
from typing import Literal, Self
from urllib.parse import unquote, urlsplit

from email_validator import EmailNotValidError, validate_email
from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# For one pool of one server process.
_LARGEST_POOL = 20
# The password in docker-compose.yml, .env.example and DB_URL below: everybody knows it.
_DEFAULT_DB_PASSWORD = "app"


class CommonSettings(BaseSettings):
    # The name players see. It is also the API title and the `service` in logs.
    APP_NAME: str = Field(default="Catan")
    DEBUG_MODE: bool = Field(default=False)
    ENVIRONMENT: str = Field(default="local")


class DatabaseSettings(BaseSettings):
    # The app is Postgres-only. The default matches .env.example (the
    # docker-compose `db` service published on localhost).
    DB_URL: str = Field(default="postgresql://app:app@localhost:5432/app")
    # The most connections of all server processes together, old and new ones during a
    # restart. A Postgres that nobody set up allows 100 (max_connections), and some must
    # stay free for migrations and operators. docker-compose.yml allows more.
    DB_CONNECTIONS: int = Field(default=80, ge=1)
    # The most connections that one server process uses for HTTP requests, and for
    # sockets: apart, so that no crowd of requests can hold up a move. Each process has
    # one more, to hear the others. 0: a half each of its share of DB_CONNECTIONS.
    DB_POOL_SIZE: int = Field(default=0, ge=0)
    DB_PLAY_POOL_SIZE: int = Field(default=0, ge=0)
    # How long an operation waits for its turn when all of them are busy.
    DB_POOL_TIMEOUT_SECONDS: float = Field(default=15, gt=0)
    DB_POOL_PRE_PING: bool = Field(default=False)
    # A statement that waits this long for a lock fails.
    DB_LOCK_TIMEOUT_MS: int = Field(default=3_000, ge=1)
    # Postgres drops a transaction that does nothing for this long, and its locks:
    # a server that hangs in one would keep a game locked for ever.
    DB_IDLE_IN_TRANSACTION_TIMEOUT_MS: int = Field(default=10_000, ge=1)
    # Postgres ends a transaction that lasts this long in all. The limit above does not
    # see a server that hangs between two messages of one statement.
    DB_TRANSACTION_TIMEOUT_MS: int = Field(default=15_000, ge=1)


class ProcessSettings(BaseSettings):
    # How many processes ``app.modules.play.supervisor`` runs. One plays about 100 busy
    # games; more than the machine has processors does not help.
    SERVER_PROCESSES: int = Field(default=2, ge=1, le=8)
    # The supervisor sets it for its servers: where to say that they are well.
    SUPERVISOR_PIPE: int | None = None
    # And this: a folder for what its processes share. Empty: this process is alone.
    SHARED_FOLDER: str = ""


class BusySettings(BaseSettings):
    # A server process that comes this late to everything, on average over 5 s, takes
    # nothing new until it is better: app/core/busy.py. Measured with 6 processors: 2 to 4
    # ms late with 200 games, 12 to 40 with 300, when moves already take a second.
    BUSY_LAG_MS: float = Field(default=25, gt=0)


class EngineSettings(BaseSettings):
    # Holds <rules version>/libengine.so, one folder per version. The Docker image
    # sets it. Empty: build the library of this checkout (app/engine/build.py).
    ENGINE_LIBRARY_DIR: str = Field(default="")
    # Rooms may also choose expansions that are not complete yet
    # (app/modules/rooms/expansions.py). For the test suites and for development.
    UNFINISHED_EXPANSIONS: bool = Field(default=False)


class MetricsSettings(BaseSettings):
    # Where Prometheus reads the metrics. 0: nowhere. The server processes take this port
    # and the next ones, one each. It has no password: never let players reach it.
    METRICS_PORT: int = Field(default=0, ge=0, le=65_528)
    METRICS_HOST: str = Field(default="127.0.0.1")
    # How often a process looks for conditions that need a person.
    METRICS_CHECK_SECONDS: float = Field(default=10, gt=0)


class CORSSettings(BaseSettings):
    FRONTEND_URL: str = Field(default="http://localhost:3000")

    @field_validator("FRONTEND_URL")
    @classmethod
    def _as_browsers_write_it(cls, address: str) -> str:
        # Compared with the Origin of a browser, which has small letters and no path.
        origin = address.rstrip("/").lower()
        if "://" in origin and origin.count("/") > 2:
            raise ValueError("write only the address, without a path")
        return origin


class OAuthSettings(BaseSettings):
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:9095/auth/oauth/google/callback"
    # An OpenID server to use in place of Google, for the test suites. Whoever runs it
    # can sign in as anybody, so it needs ENVIRONMENT=test and an address of this
    # machine. Google's own addresses are in app/user/auth/openid.py, not settings.
    GOOGLE_TEST_SERVER: str = ""


class SignUpSettings(BaseSettings):
    # Accounts with an email and a password can be made. Off: new accounts come only from
    # Google, and who already has a password still signs in with it. The test suites and
    # a computer without Google turn it on.
    EMAIL_SIGN_UP: bool = False


class GuestSettings(BaseSettings):
    # Guests one client address can create per hour. People who share a home or
    # school network share an address, so keep room for a few tables.
    GUEST_LIMIT_PER_HOUR: int = Field(default=20, ge=1)
    # Accounts one client address can create per hour. Every try counts.
    REGISTRATION_LIMIT_PER_HOUR: int = Field(default=20, ge=1)
    # How often each server process deletes ended sessions and used tokens.
    LOGIN_SWEEP_SECONDS: float = Field(default=600, gt=0)
    # A guest has no password: when the session ends, the guest is lost.
    GUEST_SESSION_DAYS: int = Field(default=30, ge=1)
    # Age at which app.user.cleanup_guests deletes a guest that never played.
    GUEST_RETENTION_DAYS: int = Field(default=30, ge=1)


class MailSettings(BaseSettings):
    """The mail server that sends our emails. Without one the app sends none."""

    SMTP_HOST: str = ""
    # 0: the usual one of SMTP_TLS, which is 587, 465 or 25.
    SMTP_PORT: int = Field(default=0, ge=0, le=65_535)
    # Both or none.
    SMTP_USER: str = ""
    SMTP_PASSWORD: SecretStr = SecretStr("")
    # starttls: it begins in the clear and must change to TLS. tls: TLS from the start.
    SMTP_TLS: Literal["starttls", "tls", "none"] = "starttls"
    # Who the emails are from. People answer to it. The name is APP_NAME if empty.
    MAIL_FROM: str = ""
    MAIL_FROM_NAME: str = ""
    # Emails that one client address can ask for per hour, for whomever.
    EMAIL_LIMIT_PER_HOUR: int = Field(default=20, ge=1)
    # How often each server process looks for emails to send.
    EMAIL_SEARCH_SECONDS: float = Field(default=2, gt=0)

    @property
    def sends_emails(self) -> bool:
        return bool(self.SMTP_HOST)


_USUAL_SMTP_PORTS = {"starttls": 587, "tls": 465, "none": 25}


class PasswordSettings(BaseSettings):
    # What one password hash costs. "minimal" protects nothing: it is for test
    # suites, which make hundreds of accounts, and needs ENVIRONMENT=test.
    PASSWORD_HASH_COST: Literal["standard", "minimal"] = Field(default="standard")


class SocketSettings(BaseSettings):
    # What one socket may send: WS-LIMIT-1 of contracts/socket.md. Change them only
    # to play whole games at full speed, in tests and measurements.
    WS_MESSAGES_PER_SECOND: float = Field(default=5, gt=0)
    WS_MESSAGE_BURST: int = Field(default=20, ge=1)
    # Open sockets of one client address that have not signed in yet. After a restart a
    # whole school comes back from one address, but each needs only a moment.
    WS_UNSIGNED_PER_ADDRESS: int = Field(default=60, ge=1)
    # All open sockets of one client address. A person has at most five.
    WS_SOCKETS_PER_ADDRESS: int = Field(default=150, ge=1)
    # A person who is away from a waiting room for this long leaves it, so that the
    # others can start.
    ROOM_ABSENCE_SECONDS: float = Field(default=300, gt=0)


class ClockSettings(BaseSettings):
    """Times of contracts/socket.md. Change them only to make tests quick."""

    # A clock that is not `turn_seconds` (WS-CLOCK-3), and what the network may take.
    CLOCK_SHORT_SECONDS: float = Field(default=30, gt=0)
    CLOCK_TOLERANCE_SECONDS: float = Field(default=1, ge=0)
    # What a person who takes their seat back has at least (WS-AWAY-4).
    CLOCK_RESUME_SECONDS: float = Field(default=10, ge=0)
    # Of one absence, of all of them in a game, and the time to come back before
    # grace when a server or a game starts (WS-AWAY-1, WS-CLOCK-4).
    GRACE_SECONDS: float = Field(default=60, ge=0)
    GRACE_TOTAL_SECONDS: float = Field(default=180, ge=0)
    GRACE_START_SECONDS: float = Field(default=30, ge=0)
    # A private game with no person connected for this long is stopped (WS-AWAY-6).
    EMPTY_GAME_SECONDS: float = Field(default=600, gt=0)
    # How often a server process stores that it is alive, and after how long without
    # that it counts as ended.
    PROCESS_ALIVE_SECONDS: float = Field(default=5, gt=0)
    PROCESS_ENDED_SECONDS: float = Field(default=15, gt=0)
    # After how long without hearing the others, while the database works, the
    # supervisor replaces it.
    PROCESS_DEAF_SECONDS: float = Field(default=15, gt=0)
    # How often each process looks for games whose deadline passed.
    DEADLINE_SEARCH_SECONDS: float = Field(default=0.25, gt=0)


class SpectatorSettings(BaseSettings):
    # How far behind the game its spectators are, so that nobody can tell a player
    # something in time (WS-HIDE-3). Shorten it only to make tests quick.
    SPECTATOR_DELAY_SECONDS: float = Field(default=60, gt=0)


class BotSettings(BaseSettings):
    # The pause before a bot's move, give or take 30%: in general, where it decides
    # what to build, and when no person can come back to the game.
    BOT_PAUSE_SECONDS: float = Field(default=0.9, ge=0)
    BOT_BUILD_PAUSE_SECONDS: float = Field(default=1.6, ge=0)
    BOT_ALONE_PAUSE_SECONDS: float = Field(default=0.25, ge=0)
    # How long a bot waits for people to answer its offer.
    BOT_OFFER_SECONDS: float = Field(default=8, ge=0)


class CredentialsSettings(BaseSettings):
    """Credentials to use in the app for various services"""

    SENTRY_DSN: str = ""
    SENTRY_TRACES_SAMPLE_RATE: float = 0.0
    SENTRY_PROFILES_SAMPLE_RATE: float = 0.0


class LoggingSettings(BaseSettings):
    """Logging configuration settings."""

    LOG_LEVEL: str = Field(default="INFO")
    LOG_FORMAT: str = Field(default="console")  # "console" or "json"
    VERSION: str | None = Field(default=None)
    COMMIT_HASH: str | None = Field(default=None)
    INSTANCE_ID: str | None = Field(default=None)


class Settings(
    CommonSettings,
    CredentialsSettings,
    DatabaseSettings,
    ProcessSettings,
    BusySettings,
    EngineSettings,
    MetricsSettings,
    CORSSettings,
    OAuthSettings,
    SignUpSettings,
    GuestSettings,
    MailSettings,
    PasswordSettings,
    SocketSettings,
    ClockSettings,
    SpectatorSettings,
    BotSettings,
    LoggingSettings,
):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        # An error must not print the settings: some are secrets.
        hide_input_in_errors=True,
    )

    @model_validator(mode="after")
    def _share_connections(self) -> Self:
        share = self.DB_CONNECTIONS // (2 * self.SERVER_PROCESSES) - 1
        self.DB_POOL_SIZE = self.DB_POOL_SIZE or min(_LARGEST_POOL, share // 2)
        self.DB_PLAY_POOL_SIZE = self.DB_PLAY_POOL_SIZE or min(
            _LARGEST_POOL, share - share // 2
        )
        if self.DB_PLAY_POOL_SIZE < 2:
            # One settles an outage while others change the games (`processes.py`).
            raise ValueError("DB_PLAY_POOL_SIZE must be at least 2")
        return self

    @model_validator(mode="after")
    def _safe_when_online(self) -> Self:
        # The players' address tells whether this is a server on the internet: it must be
        # right for anybody to play. ENVIRONMENT is "local" when nobody sets it.
        if _is_private(urlsplit(self.FRONTEND_URL).hostname or ""):
            return self
        problems = []
        if self.ENVIRONMENT.lower() in ("", "local", "test"):
            problems.append("ENVIRONMENT: set it to production")
        if not self.FRONTEND_URL.startswith("https://"):
            problems.append(
                f"FRONTEND_URL: {self.FRONTEND_URL} must start with https://, or "
                "anybody on the way can read passwords and sessions"
            )
        if self.GOOGLE_CLIENT_ID and not self.GOOGLE_REDIRECT_URI.startswith(
            "https://"
        ):
            problems.append(
                f"GOOGLE_REDIRECT_URI: {self.GOOGLE_REDIRECT_URI} must start with "
                "https://"
            )
        if self.DEBUG_MODE:
            problems.append("DEBUG_MODE: set it to false")
        if unquote(urlsplit(self.DB_URL).password or "") == _DEFAULT_DB_PASSWORD:
            problems.append(
                "POSTGRES_PASSWORD: the database has the default password. Change it as "
                'README.md says under "Change the database credentials"'
            )
        if problems:
            raise ValueError("\n".join(problems))
        return self

    @model_validator(mode="after")
    def _whole_mail_server(self) -> Self:
        password = self.SMTP_PASSWORD.get_secret_value()
        if not (self.SMTP_HOST or self.SMTP_USER or password or self.MAIL_FROM):
            return self
        problems = []
        if not self.SMTP_HOST:
            problems.append("SMTP_HOST: set the mail server too, or none of these")
        if bool(self.SMTP_USER) != bool(password):
            missing = "SMTP_PASSWORD" if self.SMTP_USER else "SMTP_USER"
            problems.append(f"{missing}: set the user and the password, or neither")
        if not self.MAIL_FROM:
            problems.append("MAIL_FROM: set the address that the emails come from")
        else:
            try:
                validate_email(
                    self.MAIL_FROM, check_deliverability=False, allow_smtputf8=False
                )
            except EmailNotValidError:
                problems.append(
                    "MAIL_FROM: it must be only an address, such as game@example.com"
                )
        if not self.MAIL_FROM_NAME.isprintable():
            problems.append("MAIL_FROM_NAME: it must be one line")
        if self.SMTP_TLS == "none" and not _is_internal(self.SMTP_HOST):
            problems.append(
                "SMTP_TLS: none is only for a mail server on this machine or its own "
                "network. Set starttls or tls"
            )
        if self.SMTP_TLS == "starttls" and self.SMTP_PORT == 465:
            problems.append("SMTP_TLS: port 465 needs tls")
        if problems:
            raise ValueError("\n".join(problems))
        self.SMTP_PORT = self.SMTP_PORT or _USUAL_SMTP_PORTS[self.SMTP_TLS]
        return self

    @model_validator(mode="after")
    def _weak_hashes_only_in_tests(self) -> Self:
        # ENVIRONMENT is "local" when nobody sets it, also on a server, so
        # "local" does not prove that this is not production.
        if self.PASSWORD_HASH_COST != "standard" and self.ENVIRONMENT != "test":
            raise ValueError(
                f"PASSWORD_HASH_COST={self.PASSWORD_HASH_COST} needs ENVIRONMENT=test"
            )
        return self

    @model_validator(mode="after")
    def _only_google_outside_tests(self) -> Self:
        if self.GOOGLE_TEST_SERVER:
            if self.ENVIRONMENT != "test":
                raise ValueError("GOOGLE_TEST_SERVER needs ENVIRONMENT=test")
            # The whole text: a parser and a browser may read odd addresses differently.
            if not re.fullmatch(
                r"http://127\.0\.0\.1:\d{1,5}", self.GOOGLE_TEST_SERVER
            ):
                raise ValueError("GOOGLE_TEST_SERVER must be http://127.0.0.1:<port>")
        return self


def _is_private(host: str) -> bool:
    """Whether only this machine or its own network can open this address.

    There plain http is right: no authority gives a certificate for such an address.
    """
    if host == "localhost" or host.endswith((".localhost", ".local")):
        return True
    try:
        return not ipaddress.ip_address(host).is_global
    except ValueError:
        return False


def _is_internal(host: str) -> bool:
    """Like _is_private, also for the name of a container, which has no dot."""
    return _is_private(host) or ("." not in host and ":" not in host)


def _load() -> Settings:
    """Read the settings, or end with one line for each one to change."""
    try:
        return Settings()
    except ValidationError as error:
        lines = []
        for issue in error.errors():
            reason = issue.get("ctx", {}).get("error") or issue["msg"]
            name = "".join(f"{part}: " for part in issue["loc"])
            lines += [f"- {name}{line}" for line in str(reason).splitlines()]
        raise SystemExit(
            "\n".join(["The server does not start with these settings:", *lines])
        ) from error


settings = _load()
