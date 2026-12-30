"""Column types for what must never leave the server: game state and entropy.

The value comes back wrapped in ``pydantic.Secret``. Its repr is ``**********``,
a response schema with a plain field (``state: dict``) fails instead of sending
it, and reading it takes an explicit ``.get_secret_value()``. A route without a
response schema fails too: see ``_refuse_to_encode``.
"""

from typing import Any, NoReturn

from fastapi import encoders
from pydantic import Secret
from sqlalchemy import JSON, Dialect, LargeBinary
from sqlalchemy.types import TypeDecorator


def _refuse_to_encode(_value: Secret[Any]) -> NoReturn:
    raise TypeError("A Secret must not leave the server")


# FastAPI's encoder opens any object it does not know, and would send the content.
encoders.ENCODERS_BY_TYPE[Secret] = _refuse_to_encode
encoders.encoders_by_class_tuples[_refuse_to_encode] = (Secret,)


class SecretJSON(TypeDecorator[Secret[dict[str, Any]]]):
    """JSON, not JSONB: the engine compares states by bytes, so key order matters."""

    impl = JSON(none_as_null=True)
    cache_ok = True

    def process_bind_param(
        self, value: Secret[dict[str, Any]] | None, dialect: Dialect
    ) -> dict[str, Any] | None:
        return None if value is None else value.get_secret_value()

    def process_result_value(
        self, value: dict[str, Any] | None, dialect: Dialect
    ) -> Secret[dict[str, Any]] | None:
        return None if value is None else Secret(value)


class SecretBinary(TypeDecorator[Secret[bytes]]):
    impl = LargeBinary
    cache_ok = True

    def process_bind_param(
        self, value: Secret[bytes] | None, dialect: Dialect
    ) -> bytes | None:
        return None if value is None else value.get_secret_value()

    def process_result_value(
        self, value: bytes | None, dialect: Dialect
    ) -> Secret[bytes] | None:
        return None if value is None else Secret(value)
