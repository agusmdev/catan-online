"""Turns a text into an email: plain text, and simple HTML with the look of the game.

The HTML asks for nothing outside the email and has no tracker. Its one picture, the
app's icon, travels inside and says nothing that the text does not. Colours are those of
DESIGN.md, each on a background of its own, so it can be read with pictures off, in a dark
mail program that knows the night colours, and in one that turns them around by itself.
"""

import uuid
from email.headerregistry import Address
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import format_datetime, localtime
from functools import lru_cache
from html import escape
from pathlib import Path

from app.core.config import settings
from app.modules.mail.texts import Text

_PICTURE = Path(__file__).with_name("icon.png")

_PAGE = """\
<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<meta name="color-scheme" content="light dark">
<meta name="supported-color-schemes" content="light dark">
<title>{subject}</title>
<style>
:root {{ color-scheme: light dark; }}
@media (prefers-color-scheme: dark) {{
  .table {{ background: #120c0a !important; }}
  .sheet {{ background: #291e25 !important; border-color: #b3271b #4b3b43 #4b3b43 !important; }}
  .ink {{ color: #eadcbd !important; }}
  .faint {{ color: #c2af92 !important; }}
  .link {{ color: #f2937c !important; }}
}}
</style>
</head>
<body class="table" style="margin:0;padding:0;background:#2a1c15">
<table role="presentation" class="table" width="100%" cellpadding="0" cellspacing="0" style="background:#2a1c15">
<tr><td align="center" style="padding:24px 12px">
<table role="presentation" class="sheet" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;background:#f7edd2;border:1px solid #d3bf90;border-top:6px solid #b3271b;border-radius:10px">
<tr><td class="ink" style="padding:24px;color:#1d1420;font:17px/1.5 'Alegreya Sans',Candara,'Trebuchet MS',sans-serif">
<p class="ink" style="margin:0 0 20px;color:#1d1420;font:bold 20px/40px Georgia,serif"><img src="cid:{picture}" width="40" height="40" alt="" style="vertical-align:middle;margin-right:10px;border:0">{app}</p>
<h1 class="ink" style="margin:0 0 16px;color:#1d1420;font:bold 26px/1.25 Georgia,serif">{title}</h1>
{body}
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>
"""
_PARAGRAPH = '<p style="margin:0 0 14px">{}</p>'
_FAINT = '<p class="faint" style="margin:0 0 10px;color:#54433d;font-size:15px">{}</p>'
_BUTTON = """\
<p style="margin:22px 0"><a href="{link}" style="display:inline-block;padding:12px 22px;background:#b3271b;border:1px solid #96190f;border-radius:6px;color:#fff8e8;font-weight:bold;text-decoration:none">{label}</a></p>
"""
_PLAIN_LINK = """\
<p class="faint" style="margin:0 0 14px;color:#54433d;font-size:14px">Si el botón no se abre, copia esta dirección en tu navegador:<br><a class="link" href="{link}" style="color:#a32015;word-break:break-all">{link}</a></p>
"""


def write(text: Text, recipient: str, email_id: uuid.UUID) -> bytes:
    """Return the whole email, as it goes to the mail server."""
    domain = settings.MAIL_FROM.rpartition("@")[2]
    # A name in the address of the recipient that is not ASCII needs a server that
    # knows SMTPUTF8, which `smtp.py` makes sure of.
    policy = SMTP.clone(utf8=not recipient.rpartition("@")[0].isascii())
    message = EmailMessage(policy=policy)
    message["Subject"] = text.subject
    message["From"] = Address(
        settings.MAIL_FROM_NAME or settings.APP_NAME, addr_spec=settings.MAIL_FROM
    )
    message["To"] = recipient
    message["Date"] = format_datetime(localtime())
    # The same in every try, so that a mail program can tell a copy.
    message["Message-ID"] = f"<{email_id}@{domain}>"
    # No holiday replies, please (RFC 3834).
    message["Auto-Submitted"] = "auto-generated"

    message.set_content(_plain(text))
    picture = f"icon@{domain}"
    message.add_alternative(_html(text, picture), subtype="html")
    html = message.get_payload()[1]  # type: ignore[index]  # the parts of the email
    html.add_related(_icon(), "image", "png", cid=f"<{picture}>", disposition="inline")
    return message.as_bytes()


@lru_cache
def _icon() -> bytes:
    return _PICTURE.read_bytes()


def _plain(text: Text) -> str:
    parts = [text.title, *text.before]
    if text.link:
        parts.append(f"{text.button}:\n{text.link}")
    return "\n\n".join([*parts, *text.after, f"-- \n{settings.APP_NAME}"]) + "\n"


def _html(text: Text, picture: str) -> str:
    link = escape(text.link)
    body = [_PARAGRAPH.format(escape(part)) for part in text.before]
    if link:
        body.append(_BUTTON.format(link=link, label=escape(text.button)))
    body += [_FAINT.format(escape(part)) for part in text.after]
    if link:
        body.append(_PLAIN_LINK.format(link=link))
    return _PAGE.format(
        subject=escape(text.subject),
        title=escape(text.title),
        app=escape(settings.APP_NAME),
        picture=picture,
        body="\n".join(body),
    )
