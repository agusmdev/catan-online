"""What each email says, in neutral Latin American Spanish with "tú"."""

from dataclasses import dataclass

from app.core.config import settings
from app.modules.mail.models import EmailKind


@dataclass(frozen=True)
class Text:
    subject: str
    title: str
    # Paragraphs, before and after the button.
    before: tuple[str, ...]
    after: tuple[str, ...] = ()
    button: str = ""
    link: str = ""


def text_of(kind: EmailKind, name: str, token: str = "") -> Text:
    """Return the email of this kind for the player with this name."""
    app = settings.APP_NAME
    match kind:
        case EmailKind.CONFIRM_ADDRESS:
            return Text(
                subject=f"Confirma tu correo en {app}",
                title="Confirma tu correo",
                before=(
                    f"Hola, {name}:",
                    f"Tu cuenta de {app} usa este correo. Confírmalo para que sepamos "
                    "que es tuyo.",
                ),
                button="Confirmar mi correo",
                link=_page("/confirmar-correo", token),
                after=(
                    "El enlace vale por 24 horas y se usa una sola vez.",
                    "¿No tienes una cuenta con ese nombre? Entonces alguien escribió tu "
                    "correo por error: no lo confirmes y borra este mensaje.",
                ),
            )
        case EmailKind.RESET_PASSWORD:
            return Text(
                subject=f"Cambia tu contraseña de {app}",
                title="Cambia tu contraseña",
                before=(
                    f"Hola, {name}:",
                    f"Alguien pidió una contraseña nueva para tu cuenta de {app}. Si "
                    "fuiste tú, elígela aquí.",
                ),
                button="Elegir otra contraseña",
                link=_page("/cambiar-contrasena", token),
                after=(
                    "El enlace vale por una hora y se usa una sola vez. Al cambiarla "
                    "cerramos tu sesión en todos los dispositivos.",
                    "¿No la pediste tú? Borra este mensaje: tu contraseña sigue igual. "
                    "No le pases el enlace a nadie.",
                ),
            )
        case EmailKind.ADDRESS_CHANGED:
            return Text(
                subject=f"Cambió el correo de tu cuenta de {app}",
                title="Cambió el correo de tu cuenta",
                before=(
                    f"Hola, {name}:",
                    f"Tu cuenta de {app} ahora usa otro correo. Este ya no sirve para "
                    "iniciar sesión ni para recuperarla.",
                    "Si lo cambiaste tú, no tienes que hacer nada.",
                    "Si no fuiste tú, alguien entró en tu cuenta. Responde a este "
                    "mensaje cuanto antes para que podamos devolvértela. Si usas la "
                    "misma contraseña en otros sitios, cámbiala allí.",
                ),
            )
        case EmailKind.PASSWORD_CHANGED:
            return Text(
                subject=f"Cambió tu contraseña de {app}",
                title="Cambió tu contraseña",
                before=(
                    f"Hola, {name}:",
                    f"Tu cuenta de {app} tiene una contraseña nueva, y cerramos las "
                    "sesiones que estaban abiertas en otros dispositivos.",
                    "Si la cambiaste tú, no tienes que hacer nada.",
                    "Si no fuiste tú, pide otra contraseña ahora mismo. Así se cierran "
                    "todas las sesiones, también la de quien la cambió.",
                ),
                button="Pedir otra contraseña",
                link=_page("/recuperar"),
            )


def test_text() -> Text:
    """The email of ``python -m app.modules.mail test``."""
    app = settings.APP_NAME
    return Text(
        subject=f"Correo de prueba de {app}",
        title="Los correos funcionan",
        before=(
            f"Este es un correo de prueba de {app}. Si lo lees, el servidor ya puede "
            "enviar correos a los jugadores.",
            "Si estaba en la carpeta de spam, revisa SPF, DKIM y DMARC en tu dominio.",
        ),
        button=f"Abrir {app}",
        link=_page("/"),
    )


def _page(path: str, token: str = "") -> str:
    # After "#": browsers send that part to no server, so the token is in no log.
    address = f"{settings.FRONTEND_URL.rstrip('/')}{path}"
    return f"{address}#token={token}" if token else address
