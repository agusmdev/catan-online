"""Block and report exceptions."""

from app.exceptions import HTTPExceptionMixin


class CannotBlockYourselfError(HTTPExceptionMixin):
    detail = "You cannot block yourself"
    error_code = "cannot_block_yourself"
    status_code = 409


class BlockLimitReachedError(HTTPExceptionMixin):
    detail = "You have blocked too many people"
    error_code = "block_limit_reached"
    status_code = 409


class CannotReportYourselfError(HTTPExceptionMixin):
    detail = "You cannot report yourself"
    error_code = "cannot_report_yourself"
    status_code = 409


class AlreadyReportedError(HTTPExceptionMixin):
    detail = "You already reported this person for this game"
    error_code = "already_reported"
    status_code = 409


class ReportLimitReachedError(HTTPExceptionMixin):
    detail = "You sent too many reports today"
    error_code = "report_limit_reached"
    status_code = 429
