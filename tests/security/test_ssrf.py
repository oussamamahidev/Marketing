"""Untrusted media references cannot escape the centralized exact-host policy."""

from typing import Any
from uuid import uuid4

import pytest
from pydantic import ValidationError

from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.infrastructure.integrations.content_hub.schemas import CreativeMetadata
from marketing_ai.security.ssrf import validate_media_url

HOSTS = frozenset({"media.approved.test"})


@pytest.mark.parametrize(
    "url",
    [
        "https://media.approved.test/image.jpg",
        "https://media.approved.test:443/image.jpg?signature=synthetic",
    ],
)
def test_approved_https_metadata(url: str) -> None:
    assert validate_media_url(url, approved_hosts=HOSTS) == url


@pytest.mark.parametrize(
    "url",
    [
        "http://media.approved.test/image",
        "file:///etc/passwd",
        "gopher://media.approved.test",
        "https://127.0.0.1/image",
        "https://169.254.169.254/latest/meta-data",
        "https://[::1]/image",
        "https://2130706433/image",
        "https://0177.0.0.1/image",
        "https://0x7f000001/image",
        "https://localhost/image",
        "https://localhost./image",
        "https://media.approved.test.evil.test/image",
        "https://evilmedia.approved.test/image",
        "https://media.approved.test./image",
        "https://media.approved.test:8443/image",
        "https://user:password@media.approved.test/image",
        "https://evil.test@media.approved.test/image",
        "https://media.approved.test#fragment",
        "https://media.approved.test%2e.evil.test/image",
        "https://media.approved.test\\@evil.test/image",
        "https://media.approved.test/\nimage",
        " https://media.approved.test/image",
        "https://[broken",
        "https://media.approved.test:bad/image",
        "https://média.approved.test/image",
        "//media.approved.test/image",
        "",
    ],
)
def test_ssrf_and_parser_ambiguity_denied(url: str) -> None:
    with pytest.raises(ValueError, match="approved HTTPS"):
        validate_media_url(url, approved_hosts=HOSTS)


@pytest.mark.parametrize("host", ["127.0.0.1", "169.254.169.254", "::1", "localhost", "2130706433"])
def test_even_approved_literal_or_loopback_is_denied(host: str) -> None:
    url = f"https://[{host}]/" if ":" in host else f"https://{host}/"
    with pytest.raises(ValueError):
        validate_media_url(url, approved_hosts=frozenset({host}))


def test_malformed_provider_url_becomes_canonical_boundary_error() -> None:
    with pytest.raises(ApplicationError) as failure:
        CreativeMetadata.from_payload(
            {
                "creative_id": str(uuid4()),
                "seller_id": str(uuid4()),
                "name": "Creative",
                "media_url": "https://[broken",
                "media_type": "image",
                "status": "APPROVED",
            },
            approved_storage_hosts=HOSTS,
        )
    assert failure.value.code == ErrorCode.UPSTREAM_INVALID_RESPONSE


@pytest.mark.parametrize(
    "host",
    [
        "127.0.0.1",
        "localhost",
        "media.local",
        "media.internal",
        "2130706433",
        "media.approved.test.",
        "MEDIA.approved.test",
        "media approved.test",
        "*.approved.test",
        "media:443",
        "-media.approved.test",
        "media.approved..test",
    ],
)
def test_bad_storage_allowlist_fails_configuration(
    settings_values: dict[str, Any], host: str
) -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None, **(settings_values | {"CONTENT_HUB_APPROVED_STORAGE_HOSTS": [host]})
        )
