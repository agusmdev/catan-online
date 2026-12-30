"""A small mail server that keeps every email and sends none: an SMTP catch-all.

It is a real SMTP server in its own process, for this machine only. Both test suites run
it, and it is good to look at an email by hand:

    python -m tests.e2e.mail_server --folder DIR [--port N]

It prints its port when it listens. Each email is a file in DIR, `<number>-<to>.eml`,
which appears complete. The recipient decides how it answers:

``refused@...``  this address does not exist (550, for good)
``later@...``    not now (451)
``lost@...``     the connection breaks after the text, without an answer
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
import threading
from itertools import count
from pathlib import Path


class CatchAll:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.numbers = count(1)

    async def serve(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        try:
            await self._talk(reader, writer)
        except (ConnectionError, asyncio.IncompleteReadError):
            pass
        finally:
            writer.close()

    async def _talk(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        def say(line: str) -> None:
            writer.write(f"{line}\r\n".encode())

        say("220 catch-all")
        recipient = ""
        while line := (await reader.readline()).decode(errors="replace").strip():
            command = line.upper()
            if command.startswith("EHLO"):
                say("250-catch-all")
                say("250 SMTPUTF8")
            elif command.startswith("RCPT TO:"):
                recipient = line[8:].strip().strip("<>")
                name = recipient.partition("@")[0]
                answers = {"refused": "550 no such person", "later": "451 not now"}
                say(answers.get(name, "250 ok"))
            elif command == "DATA":
                say("354 go on")
                await writer.drain()
                content = await reader.readuntil(b"\r\n.\r\n")
                self._keep(recipient, content[:-3].replace(b"\r\n..", b"\r\n."))
                if recipient.startswith("lost@"):
                    return
                say("250 kept")
            elif command == "QUIT":
                say("221 bye")
                return
            else:
                say("250 ok")
            await writer.drain()

    def _keep(self, recipient: str, content: bytes) -> None:
        name = f"{next(self.numbers):05}-{recipient.replace('/', '_')}.eml"
        unfinished = self.folder / f".{name}"
        unfinished.write_bytes(content)
        unfinished.rename(self.folder / name)


def _stop_at_end_of_input() -> None:
    # The test process holds the other end: it closes however that process ends.
    sys.stdin.buffer.read()
    os._exit(0)


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--until-eof", action="store_true")
    options = parser.parse_args()
    if options.until_eof:
        threading.Thread(target=_stop_at_end_of_input, daemon=True).start()
    options.folder.mkdir(parents=True, exist_ok=True)
    server = await asyncio.start_server(
        CatchAll(options.folder).serve, "127.0.0.1", options.port
    )
    print(server.sockets[0].getsockname()[1], flush=True)
    await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
