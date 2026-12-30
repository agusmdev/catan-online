"""The WebSocket of the web server, with less memory for each person.

``UVICORN_WS`` names it: in the ``Dockerfile``, both Makefiles and ``tests/e2e/stack.py``.
"""

import asyncio
from typing import Any

from uvicorn.protocols.websockets.websockets_impl import WebSocketProtocol
from websockets.extensions.permessage_deflate import ServerPerMessageDeflateFactory

# WS-SEQ-3 wants the messages compressed. A view looks much like the last one, so the
# compressor must remember more than one: 16 KB, where a message has 4 to 6. Measured on a
# game: 111 bytes for each message, where the usual 256 KB of memory make it 101 and these
# take 128. With 4 KB it would be 737.
_WINDOW_BITS = 14
_MEMORY_LEVEL = 7
# What a browser sends has a few hundred bytes.
_BROWSER_WINDOW_BITS = 12


class GameSocketProtocol(WebSocketProtocol):
    def __init__(self, *args: Any, **options: Any) -> None:
        super().__init__(*args, **options)
        self.available_extensions = [
            ServerPerMessageDeflateFactory(
                server_max_window_bits=_WINDOW_BITS,
                client_max_window_bits=_BROWSER_WINDOW_BITS,
                compress_settings={"memLevel": _MEMORY_LEVEL},
            )
        ]

    def on_task_complete(self, task: asyncio.Task[None]) -> None:
        """The app is done with this socket. The protocol and its tasks refer to each
        other, so Python frees them only when it looks through everything, minutes later
        (``app/core/garbage.py``). The compressor is most of their memory: let it go now.
        """
        super().on_task_complete(task)
        self.extensions = []
