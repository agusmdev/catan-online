"""The code in an invitation link.

8 characters out of 21 make 38 thousand million codes: with 10,000 open rooms, a
guess hits one of them once in 3.8 million tries.
"""

import secrets

INVITE_CODE_LENGTH = 8
# No 0/O, 1/I/L, 2/Z, 5/S, 8/B or U/V, and no vowels, so that no code is a word.
_ALPHABET = "CDFGHJKMNPQRTWXY34679"


def new_invite_code() -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(INVITE_CODE_LENGTH))


def normalize_invite_code(code: str) -> str:
    """Return the stored form of a code that a person typed, such as "cdfg-hjkm".

    Phones and chats put more than hyphens between the letters: long dashes, dots,
    no-break spaces, line breaks. A NUL stays, so that it is refused as everywhere.
    """
    return "".join(c for c in code if c.isalnum() or c == "\0").upper()
