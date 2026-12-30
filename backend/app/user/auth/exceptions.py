from app.exceptions import HTTPExceptionMixin


class AuthenticationError(HTTPExceptionMixin):
    detail = "Authentication error"
    error_code = "authentication_error"
    status_code = 401


class SessionExpiredError(AuthenticationError):
    detail = "Session expired"
    error_code = "session_expired"
    status_code = 401


class InvalidSessionError(AuthenticationError):
    detail = "Invalid session"
    error_code = "invalid_session"
    status_code = 401


class InactiveUserError(AuthenticationError):
    detail = "User is not allowed to login"
    error_code = "inactive_user"
    status_code = 401


class WrongPasswordError(HTTPExceptionMixin):
    """The password that confirms a change is wrong. No 401: the session is fine."""

    detail = "Wrong password"
    error_code = "wrong_password"
    status_code = 403


class ConfirmationRequiredError(HTTPExceptionMixin):
    """A session alone may not do this: somebody could have stolen it."""

    detail = "Send the password, or sign in with the provider again first"
    error_code = "confirmation_required"
    status_code = 403


class PasswordLimitReachedError(HTTPExceptionMixin):
    detail = "Too many wrong passwords. Try again later."
    error_code = "password_limit_reached"
    status_code = 429


class InvalidTokenError(HTTPExceptionMixin):
    detail = "Invalid or expired token"
    error_code = "invalid_token"
    status_code = 400


class EmailAlreadyVerifiedError(HTTPExceptionMixin):
    detail = "Email is already verified"
    error_code = "email_already_verified"
    status_code = 400


class EmailsOffError(HTTPExceptionMixin):
    detail = "This server sends no emails"
    error_code = "emails_off"
    status_code = 503


class EmailLimitReachedError(HTTPExceptionMixin):
    """The same for an email without an account: it is counted before anybody looks."""

    detail = "Too many emails were asked for. Try again later."
    error_code = "email_limit_reached"
    status_code = 429


class UserNotFoundError(HTTPExceptionMixin):
    detail = "User not found"
    error_code = "user_not_found"
    status_code = 404


class UnsupportedOAuthProviderError(HTTPExceptionMixin):
    detail = "Unsupported OAuth provider"
    error_code = "unsupported_oauth_provider"
    status_code = 400


class OAuthProviderError(HTTPExceptionMixin):
    """The provider did not complete the sign-in: it rejected the code or was unreachable."""

    detail = "The sign-in provider did not complete the sign-in"
    error_code = "provider_error"
    status_code = 502


class SignInExpiredError(HTTPExceptionMixin):
    """The callback is not of a sign-in that this browser started and did not finish."""

    detail = "This sign-in is not valid any more. Start again."
    error_code = "sign_in_expired"
    status_code = 400


class ProviderEmailUnverifiedError(HTTPExceptionMixin):
    detail = "The sign-in provider has not verified this email"
    error_code = "provider_email_unverified"
    status_code = 403


class EmailHasAccountError(HTTPExceptionMixin):
    """The email has an account, and nothing proves that it is this person's."""

    detail = "This email has an account. Log in with its password."
    error_code = "email_has_account"
    status_code = 409


class ProviderHasAccountError(HTTPExceptionMixin):
    """A guest wants to keep their games, but the provider account has its own user."""

    detail = "This provider account already has a user, so the guest stays a guest"
    error_code = "provider_has_account"
    status_code = 409


class RegistrationRequiredError(HTTPExceptionMixin):
    detail = "Guests cannot do this. Register first."
    error_code = "registration_required"
    status_code = 403


class AlreadyRegisteredError(HTTPExceptionMixin):
    detail = "This account is already registered"
    error_code = "already_registered"
    status_code = 409


class LoginLimitReachedError(HTTPExceptionMixin):
    """The same for an email without an account: it is counted before anybody looks."""

    detail = "Too many attempts to log in from this address. Try again later."
    error_code = "login_limit_reached"
    status_code = 429


class EmailSignUpOffError(HTTPExceptionMixin):
    detail = "New accounts are only made with Google"
    error_code = "email_sign_up_off"
    status_code = 403


class RegistrationLimitReachedError(HTTPExceptionMixin):
    detail = "Too many accounts were created from this address. Try again later."
    error_code = "registration_limit_reached"
    status_code = 429


class GuestLimitReachedError(HTTPExceptionMixin):
    detail = "Too many guests were created from this address. Try again later."
    error_code = "guest_limit_reached"
    status_code = 429
