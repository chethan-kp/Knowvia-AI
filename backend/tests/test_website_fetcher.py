import socket

import httpx
import pytest

from app.services import website_fetcher


def fake_dns_record(ip):
    return [
        (
            socket.AF_INET,
            socket.SOCK_STREAM,
            6,
            "",
            (ip, 443)
        )
    ]


# -----------------------------
# URL and SSRF validation tests
# -----------------------------

def test_valid_public_website(monkeypatch):

    monkeypatch.setattr(
        website_fetcher.socket,
        "getaddrinfo",
        lambda *args, **kwargs: fake_dns_record("8.8.8.8")
    )

    website_fetcher.validate_website_url(
        "https://example.com"
    )


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com",
        "file:///etc/passwd"
    ]
)
def test_reject_unsupported_schemes(url):

    with pytest.raises(ValueError):
        website_fetcher.validate_website_url(url)


def test_reject_url_with_credentials():

    with pytest.raises(ValueError, match="credentials"):
        website_fetcher.validate_website_url(
            "https://user:password@example.com"
        )


def test_reject_url_with_fragment():

    with pytest.raises(ValueError, match="fragments"):
        website_fetcher.validate_website_url(
            "https://example.com/page#section"
        )


def test_reject_unauthorized_port():

    with pytest.raises(ValueError, match="port"):
        website_fetcher.validate_website_url(
            "https://example.com:8443"
        )


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost",
        "http://server.local"
    ]
)
def test_reject_local_hostnames(url):

    with pytest.raises(ValueError, match="Local websites"):
        website_fetcher.validate_website_url(url)


def test_reject_private_ip_address():

    with pytest.raises(ValueError, match="Private or local"):
        website_fetcher.validate_website_url(
            "http://127.0.0.1"
        )


def test_reject_private_dns_resolution(monkeypatch):

    monkeypatch.setattr(
        website_fetcher.socket,
        "getaddrinfo",
        lambda *args, **kwargs: fake_dns_record("192.168.1.10")
    )

    with pytest.raises(ValueError, match="Private or local"):
        website_fetcher.validate_website_url(
            "https://internal.example"
        )


def test_reject_mixed_public_and_private_dns_results(monkeypatch):

    monkeypatch.setattr(
        website_fetcher.socket,
        "getaddrinfo",
        lambda *args, **kwargs: (
            fake_dns_record("8.8.8.8")
            + fake_dns_record("10.0.0.5")
        )
    )

    with pytest.raises(ValueError, match="Private or local"):
        website_fetcher.validate_website_url(
            "https://mixed.example"
        )


def test_reject_unresolvable_hostname(monkeypatch):

    def failed_dns(*args, **kwargs):
        raise socket.gaierror("DNS lookup failed")

    monkeypatch.setattr(
        website_fetcher.socket,
        "getaddrinfo",
        failed_dns
    )

    with pytest.raises(ValueError, match="could not be resolved"):
        website_fetcher.validate_website_url(
            "https://unknown.example"
        )


def test_reject_hostname_without_dns_records(monkeypatch):

    monkeypatch.setattr(
        website_fetcher.socket,
        "getaddrinfo",
        lambda *args, **kwargs: []
    )

    with pytest.raises(ValueError, match="could not be resolved"):
        website_fetcher.validate_website_url(
            "https://empty.example"
        )


def test_reject_excessively_long_url():

    long_url = "https://example.com/" + ("a" * 2050)

    with pytest.raises(ValueError, match="excessively long"):
        website_fetcher.validate_website_url(long_url)


# -----------------------------
# HTTP fetching tests
# -----------------------------

def install_mock_transport(monkeypatch, handler):

    real_client = website_fetcher.httpx.Client

    transport = httpx.MockTransport(handler)

    def mocked_client(*args, **kwargs):
        return real_client(
            *args,
            transport=transport,
            **kwargs
        )

    monkeypatch.setattr(
        website_fetcher,
        "validate_website_url",
        lambda url: "93.184.216.34"
    )

    monkeypatch.setattr(
        website_fetcher.httpx,
        "Client",
        mocked_client
    )


def test_fetch_valid_html(monkeypatch):

    html = "<html><body>Knowvia AI</body></html>"

    def handler(request):
        return httpx.Response(
            200,
            headers={"content-type": "text/html; charset=utf-8"},
            content=html
        )

    install_mock_transport(monkeypatch, handler)

    result = website_fetcher.fetch_website_html(
        "https://example.com"
    )

    assert result == html


def test_reject_redirect_response(monkeypatch):

    def handler(request):
        return httpx.Response(
            302,
            headers={"Location": "https://another.example"}
        )

    install_mock_transport(monkeypatch, handler)

    with pytest.raises(ValueError, match="redirects"):
        website_fetcher.fetch_website_html(
            "https://example.com"
        )


def test_reject_non_html_response(monkeypatch):

    def handler(request):
        return httpx.Response(
            200,
            headers={"content-type": "application/json"},
            json={"message": "Not HTML"}
        )

    install_mock_transport(monkeypatch, handler)

    with pytest.raises(ValueError, match="HTML"):
        website_fetcher.fetch_website_html(
            "https://example.com"
        )


def test_reject_content_length_over_2mb(monkeypatch):

    def handler(request):
        return httpx.Response(
            200,
            headers={
                "content-type": "text/html",
                "content-length": str(
                    website_fetcher.MAX_HTML_SIZE + 1
                )
            },
            content=b""
        )

    install_mock_transport(monkeypatch, handler)

    with pytest.raises(ValueError, match="2 MB"):
        website_fetcher.fetch_website_html(
            "https://example.com"
        )


def test_reject_streamed_content_over_2mb(monkeypatch):

    class LargeHTMLStream(httpx.SyncByteStream):

        def __iter__(self):
            yield b"A" * website_fetcher.MAX_HTML_SIZE
            yield b"B"

        def close(self):
            pass

    def handler(request):
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            stream=LargeHTMLStream()
        )

    install_mock_transport(monkeypatch, handler)

    with pytest.raises(ValueError, match="2 MB"):
        website_fetcher.fetch_website_html(
            "https://example.com"
        )


def test_reject_invalid_content_length(monkeypatch):

    def handler(request):
        return httpx.Response(
            200,
            headers={
                "content-type": "text/html",
                "content-length": "invalid"
            },
            content=b"<html>Test</html>"
        )

    install_mock_transport(monkeypatch, handler)

    with pytest.raises(ValueError, match="Invalid website content length"):
        website_fetcher.fetch_website_html(
            "https://example.com"
        )


def test_handle_http_server_error(monkeypatch):

    def handler(request):
        return httpx.Response(
            503,
            content=b"Service unavailable"
        )

    install_mock_transport(monkeypatch, handler)

    with pytest.raises(ValueError, match="Unable to fetch website"):
        website_fetcher.fetch_website_html(
            "https://example.com"
        )
def test_fetch_pins_validated_dns_address(monkeypatch):

    dns_calls = []

    def fake_dns(hostname, port, type=None):
        dns_calls.append(hostname)

        if len(dns_calls) == 1:
            return fake_dns_record("93.184.216.34")

        return fake_dns_record("127.0.0.1")

    monkeypatch.setattr(
        website_fetcher.socket,
        "getaddrinfo",
        fake_dns
    )

    captured = {}

    def handler(request):
        captured["destination"] = request.url.host
        captured["host_header"] = request.headers.get("host")
        captured["sni_hostname"] = request.extensions.get(
            "sni_hostname"
        )

        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            content=b"<html>Safe pinned request</html>"
        )

    real_client = httpx.Client
    transport = httpx.MockTransport(handler)

    def mocked_client(*args, **kwargs):
        return real_client(
            *args,
            transport=transport,
            **kwargs
        )

    monkeypatch.setattr(
        website_fetcher.httpx,
        "Client",
        mocked_client
    )

    result = website_fetcher.fetch_website_html(
        "https://example.com/products"
    )

    assert result == "<html>Safe pinned request</html>"
    assert len(dns_calls) == 1
    assert captured["destination"] == "93.184.216.34"
    assert captured["host_header"] == "example.com"
    assert captured["sni_hostname"] == "example.com"