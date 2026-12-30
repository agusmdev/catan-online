"""Which display names are refused, and which must never be."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import DEFAULT_PASSWORD, assert_error, unique_email

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import Guest

OFFENSIVE = [
    *("puta", "PUTA", "Mierda", "El Culo", "cabrón", "Coño", "pendejos", "Nazi"),
    # Look-alikes, repeated letters and digits around.
    *("put4", "pvt4", "M13rd4", "c0ñ0", "kulo", "puuuutaaa", "puta99", "1puta", "sh1t"),
    # Spacing and capitals.
    *("p u t a", "p_u-t_a", "m i e r d a", "LaPuta", "xXputaXx", "XxPUTAxX", "pUtA"),
    # Inside a longer word.
    *("SuperMierda", "hijodeputa", "Hijo de Puta", "motherfucker", "conchatumadre"),
]
RESERVED = [
    *("Admin", "4dmin", "a d m i n", "AdminJuan", "admin_1", "Administradora"),
    *("Moderador", "mod", "Soporte", "STAFF", "Sistema", "Cuenta Oficial"),
    *("Bot", "B0T", "bot 1", "Bot Medio", "BotFacil", "Robot"),
    # The app's name: APP_NAME of ``server_environment``.
    *("Backend E2E", "b4ck3nd-e2e", "Equipo Backend-E2E", "backend_e2e 1"),
]
REAL_NAMES = [
    # Each one contains, or almost is, a word of the list.
    *("Penélope", "Vergara", "Diputado", "Computadora", "Ángulo", "Calculo"),
    *("Culiacán", "Cono Sur", "Nazareno", "Nazario", "Ignazio", "Maricarmen"),
    *("Mari Castro", "Mari Conde", "Marika", "Essex", "Scunthorpe", "Cockburn"),
    *("Dickens", "Bastardo", "Ana Lopez", "Ana L", "Viola Dora", "Fucci"),
    *("Cabrera", "Titsworth", "Pijao", "Piñera", "Therapist", "Bitcoin"),
    *("Botero", "Abbott", "Modesto", "Modric", "Badminton", "Sistemático"),
    *("Rey de backend e2e", "Robotín", "Oficialía", "Botana"),
    # Ordinary names from Latin America.
    *("José Hernández", "María José", "Concha", "Consuelo", "Dolores", "Jesús"),
    *("Ximena Ñáñez", "Íñigo", "Xóchitl", "Cuauhtémoc", "Nahuel", "Itzel", "Yamila"),
    *("Agustín Pérez", "Guadalupe", "Ángel Zorrilla", "Facundo Putallaz", "Tito"),
    *("Wilson Quispe", "Yuri Mamani", "Lautaro", "Moreno", "Negrete", "Segundo"),
    *("Asunción", "Encarnación", "Socorro", "Inmaculada", "Rosa Culebro", "Pitágoras"),
    # What the app itself gives.
    *("Jugador 1069", "Invitado 8008", "Invitado 8073", "Jugador 7175", "Lucas1807"),
]


def _refused_as(response: httpx.Response) -> str:
    return assert_error(response, 422, "validation_error")["detail"][0]["type"]


def test_names_that_nobody_may_have(new_guest: Callable[..., Guest]) -> None:
    client = new_guest().client

    def answers(names: list[str]) -> dict[str, str]:
        return {
            name: _refused_as(client.patch("/users/me", json={"display_name": name}))
            for name in names
        }

    assert answers(OFFENSIVE) == dict.fromkeys(OFFENSIVE, "display_name_not_allowed")
    assert answers(RESERVED) == dict.fromkeys(RESERVED, "display_name_reserved")
    assert client.get("/users/me").json()["display_name"] == "E2E Guest"


def test_real_names_are_fine(new_guest: Callable[..., Guest]) -> None:
    client = new_guest().client
    refused = [
        name
        for name in REAL_NAMES
        if not client.patch("/users/me", json={"display_name": name}).is_success
    ]
    assert refused == []


@pytest.mark.parametrize("path", ["/auth/register", "/auth/guest", "/register"])
def test_every_way_to_get_a_name_is_filtered(
    api: httpx.Client, new_guest: Callable[..., Guest], path: str
) -> None:
    account: dict[str, Any] = {
        "email": unique_email(),
        "raw_password": DEFAULT_PASSWORD,
    }
    client = api
    if path == "/register":  # A guest who makes an account.
        client, path = new_guest().client, "/auth/guest/register"
    body = {} if path == "/auth/guest" else account
    for name, reason in (
        ("P u t a", "display_name_not_allowed"),
        ("Soporte", "display_name_reserved"),
    ):
        assert _refused_as(client.post(path, json={**body, "display_name": name})) == (
            reason
        )
    assert client.post(path, json={**body, "display_name": "Ana"}).is_success
