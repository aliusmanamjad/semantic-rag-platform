"""Trusted-proxy resolution for forwarded headers and same-origin checks.

The immediate peer of the API is only allowed to influence `X-Forwarded-*`
when it is explicitly listed in `TRUSTED_PROXY_IPS`. Everything here is pure
string/`ipaddress` handling so it can be unit-tested without a framework.
"""

from __future__ import annotations

from ipaddress import IPv4Network, IPv6Network, ip_address
from urllib.parse import urlsplit

ProxyNetwork = IPv4Network | IPv6Network


def first_forwarded_value(headers: dict[str, str], name: str) -> str:
    """Return the first hop of a comma-separated forwarded header, if any."""
    return headers.get(name, "").split(",", 1)[0].strip()


def peer_is_trusted(peer_host: str | None, networks: tuple[ProxyNetwork, ...]) -> bool:
    """Return whether the direct peer address belongs to the trusted allow-list."""
    if peer_host is None or not networks:
        return False
    try:
        address = ip_address(peer_host)
    except ValueError:
        return False
    return any(address.version == network.version and address in network for network in networks)


def resolve_client_host(
    headers: dict[str, str],
    peer_host: str | None,
    *,
    trust_forwarded: bool,
) -> str | None:
    """Resolve the rate-limiting identity, honouring `X-Forwarded-For` only when trusted."""
    if trust_forwarded:
        forwarded = first_forwarded_value(headers, "x-forwarded-for")
        if forwarded:
            return forwarded
    return peer_host


def resolve_request_host(headers: dict[str, str], *, trust_forwarded: bool) -> str:
    """Resolve the browser-facing host, honouring `X-Forwarded-Host` only when trusted."""
    host = headers.get("host", "")
    if trust_forwarded:
        forwarded = first_forwarded_value(headers, "x-forwarded-host")
        if forwarded:
            return forwarded
    return host


def resolve_request_scheme(
    headers: dict[str, str],
    default_scheme: str,
    *,
    trust_forwarded: bool,
) -> str:
    """Resolve the browser-facing scheme, honouring `X-Forwarded-Proto` only when trusted."""
    if trust_forwarded:
        forwarded = first_forwarded_value(headers, "x-forwarded-proto")
        if forwarded:
            return forwarded
    return default_scheme


def origin_matches(origin: str, scheme: str, host: str) -> bool:
    """Return whether an `Origin` header matches the resolved scheme and host exactly."""
    parsed = urlsplit(origin)
    if not parsed.scheme or not parsed.netloc:
        return False
    return parsed.scheme.lower() == scheme.lower() and parsed.netloc.lower() == host.lower()


__all__ = [
    "ProxyNetwork",
    "first_forwarded_value",
    "origin_matches",
    "peer_is_trusted",
    "resolve_client_host",
    "resolve_request_host",
    "resolve_request_scheme",
]
