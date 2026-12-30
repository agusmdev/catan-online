"""The address of the client, for everything that needs one."""

import ipaddress

from starlette.requests import HTTPConnection


def get_client_address(connection: HTTPConnection) -> str:
    """Return the address of the connection, as uvicorn gives it.

    Never read X-Forwarded-For or X-Real-IP: anyone can write them. uvicorn
    already applies X-Forwarded-For, only from the proxies in FORWARDED_ALLOW_IPS.
    """
    return connection.client.host if connection.client else "unknown"


def network_of(client_address: str) -> str:
    """Return the address to count: an IPv6 client owns a whole /64 network."""
    try:
        address = ipaddress.ip_address(client_address)
    except ValueError:
        return client_address
    if isinstance(address, ipaddress.IPv6Address):
        if address.ipv4_mapped:
            return str(address.ipv4_mapped)
        return str(ipaddress.ip_network((int(address), 64), strict=False))
    return str(address)
