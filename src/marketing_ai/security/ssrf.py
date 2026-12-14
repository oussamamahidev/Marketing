"""Central media-reference validation; deliberately performs no retrieval.

Content Hub consumes this pure policy. No DNS lookup implies no claim of DNS
rebinding protection: a future fetcher must pin a validated public address and
revalidate every redirect, preserving TLS host verification. Tested in test_ssrf.
"""

import re
from ipaddress import ip_address
from urllib.parse import urlsplit


def validate_media_host(host: str) -> str:
    """Validate exact lowercase DNS names; protocol lengths are not policy caps."""
    labels = host.split(".")
    if (
        len(labels) < 2
        or len(host) > 253
        or host != host.lower()
        or host.endswith((".localhost", ".local", ".internal"))
        or not re.fullmatch(r"[a-z][a-z0-9-]*", labels[-1])
        or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels)
    ):
        raise ValueError("Approved media hosts must be canonical DNS names")
    return host


def validate_media_url(value: str, *, approved_hosts: frozenset[str]) -> str:
    """Accept canonical approved HTTPS DNS hosts on the standard TLS port only."""
    try:
        if not isinstance(value, str) or any(ord(char) <= 32 or ord(char) >= 127 for char in value):
            raise ValueError
        if "\\" in value:
            raise ValueError
        parsed = urlsplit(value)
        host = parsed.hostname or ""
        validate_media_host(host)
        # Forbid literals, ambiguous numeric forms, encoded authorities, suffix
        # matches and trailing dots. Approval is an exact normalized DNS name.
        if (
            parsed.scheme != "https"
            or not host
            or host not in approved_hosts
            or parsed.username is not None
            or parsed.password is not None
            or parsed.fragment
            or parsed.port not in {None, 443}
            or "%" in parsed.netloc
            or host.endswith(".")
            or host == "localhost"
            or host.endswith(".localhost")
            or "." not in host
            or all(char in "0123456789." for char in host)
        ):
            raise ValueError
        try:
            ip_address(host)
        except ValueError:
            pass
        else:
            raise ValueError
        return value
    except ValueError, TypeError:
        raise ValueError("Media URL is not an approved HTTPS reference") from None
