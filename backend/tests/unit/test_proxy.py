"""Unit tests for trusted-proxy header resolution and same-origin matching."""

from __future__ import annotations

from ipaddress import ip_network

import pytest

from app.core.proxy import (
    first_forwarded_value,
    origin_matches,
    peer_is_trusted,
    resolve_client_host,
    resolve_request_host,
    resolve_request_scheme,
)
from app.core.rate_limit import client_ip

NETWORKS = (ip_network("127.0.0.1/32"), ip_network("10.0.0.0/8"))


def test_peer_is_trusted_accepts_listed_addresses() -> None:
    assert peer_is_trusted("127.0.0.1", NETWORKS)
    assert peer_is_trusted("10.4.5.6", NETWORKS)


def test_peer_is_trusted_rejects_foreign_or_invalid_peers() -> None:
    assert not peer_is_trusted("192.0.2.10", NETWORKS)
    assert not peer_is_trusted(None, NETWORKS)
    assert not peer_is_trusted("testclient", NETWORKS)
    assert not peer_is_trusted("127.0.0.1", ())


def test_peer_is_trusted_compares_only_matching_ip_versions() -> None:
    ipv6 = (ip_network("::1/128"),)

    assert peer_is_trusted("::1", ipv6)
    assert not peer_is_trusted("127.0.0.1", ipv6)


def test_forwarded_headers_are_ignored_without_trust() -> None:
    headers = {
        "host": "api.internal:8000",
        "x-forwarded-host": "app.example",
        "x-forwarded-proto": "https",
        "x-forwarded-for": "203.0.113.9",
    }

    assert resolve_request_host(headers, trust_forwarded=False) == "api.internal:8000"
    assert resolve_request_scheme(headers, "http", trust_forwarded=False) == "http"
    assert resolve_client_host(headers, "127.0.0.1", trust_forwarded=False) == "127.0.0.1"


def test_forwarded_headers_use_the_first_hop_when_trusted() -> None:
    headers = {
        "host": "api.internal:8000",
        "x-forwarded-host": "app.example, proxy.internal",
        "x-forwarded-proto": "https, http",
        "x-forwarded-for": "203.0.113.9, 10.0.0.5",
    }

    assert resolve_request_host(headers, trust_forwarded=True) == "app.example"
    assert resolve_request_scheme(headers, "http", trust_forwarded=True) == "https"
    assert resolve_client_host(headers, "127.0.0.1", trust_forwarded=True) == "203.0.113.9"


def test_blank_forwarded_values_fall_back_to_the_direct_request() -> None:
    headers = {"host": "api.internal", "x-forwarded-host": " ", "x-forwarded-for": ""}

    assert resolve_request_host(headers, trust_forwarded=True) == "api.internal"
    assert resolve_client_host(headers, "127.0.0.1", trust_forwarded=True) == "127.0.0.1"


def test_first_forwarded_value_trims_the_first_hop() -> None:
    assert first_forwarded_value(
        {"x-forwarded-host": " app.example ,evil.example"}, "x-forwarded-host"
    ) == ("app.example")
    assert first_forwarded_value({}, "x-forwarded-host") == ""


def test_origin_matches_exact_scheme_and_authority() -> None:
    assert origin_matches("http://127.0.0.1:3000", "http", "127.0.0.1:3000")
    assert origin_matches("https://App.Example", "HTTPS", "app.example")


@pytest.mark.parametrize(
    "origin",
    [
        "http://app.example",  # scheme differs
        "https://app.example:8443",  # authority differs
        "https://evil.example",
        "null",  # sandboxed iframe
        "",
    ],
)
def test_origin_mismatches_are_rejected(origin: str) -> None:
    assert not origin_matches(origin, "https", "app.example")


def test_client_ip_honours_forwarded_only_when_trusted() -> None:
    headers = {"x-forwarded-for": "203.0.113.7"}

    assert client_ip(headers, "127.0.0.1") == "127.0.0.1"
    assert client_ip(headers, "127.0.0.1", trust_forwarded=True) == "203.0.113.7"
    assert client_ip({}, "127.0.0.1") == "127.0.0.1"
