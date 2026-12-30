import ipaddress
import socket

from urllib.parse import urlsplit, urlunsplit

import httpx


MAX_HTML_SIZE = 2 * 1024 * 1024


def validate_website_url(url: str) -> str:
    """
    Validate a public website and return its resolved IP.

    The returned IP must be used for the actual HTTP connection
    to prevent DNS rebinding.
    """

    if not url or len(url) > 2048:
        raise ValueError("Invalid or excessively long website URL")

    try:
        parsed = urlsplit(url)

        if parsed.scheme not in ("http", "https"):
            raise ValueError(
                "Only HTTP and HTTPS websites are allowed"
            )

        if not parsed.hostname:
            raise ValueError("Invalid website URL")

        if parsed.username is not None or parsed.password is not None:
            raise ValueError(
                "URLs containing credentials are not allowed"
            )

        if parsed.fragment:
            raise ValueError(
                "Website URLs containing fragments are not allowed"
            )

        hostname = parsed.hostname.lower().rstrip(".")

        expected_port = 80 if parsed.scheme == "http" else 443

        if parsed.port not in (None, expected_port):
            raise ValueError("Website port is not allowed")

        if hostname == "localhost" or hostname.endswith(
            (".localhost", ".local", ".internal", ".lan")
        ):
            raise ValueError("Local websites are not allowed")

        # Normalize internationalized domain names.
        try:
            hostname = hostname.encode("idna").decode("ascii")
        except UnicodeError as exc:
            raise ValueError("Invalid website hostname") from exc

        # Resolve an IP literal or hostname.
        try:
            literal_ip = ipaddress.ip_address(hostname)
            resolved_addresses = [literal_ip]

        except ValueError:
            try:
                address_records = socket.getaddrinfo(
                    hostname,
                    expected_port,
                    type=socket.SOCK_STREAM
                )

                resolved_addresses = [
                    ipaddress.ip_address(
                        record[4][0].split("%")[0]
                    )
                    for record in address_records
                ]

            except (socket.gaierror, OSError, ValueError) as exc:
                raise ValueError(
                    "Website hostname could not be resolved"
                ) from exc

        if not resolved_addresses:
            raise ValueError(
                "Website hostname could not be resolved"
            )

        # Reject the hostname if any resolved address is not public.
        for ip in resolved_addresses:
            if not ip.is_global:
                raise ValueError(
                    "Private or local IP addresses are not allowed"
                )

        # Return the validated address for the actual connection.
        return str(resolved_addresses[0])

    except ValueError:
        raise

    except Exception as exc:
        raise ValueError("Invalid website URL") from exc


def fetch_website_html(url: str) -> str:
    """
    Fetch HTML using the validated IP address.

    The original hostname remains in the Host header and TLS SNI.
    """

    # Resolve and validate only once.
    resolved_ip = validate_website_url(url)

    parsed = urlsplit(url)

    hostname = parsed.hostname.lower().rstrip(".")

    hostname = hostname.encode("idna").decode("ascii")

    original_ip = None

    try:
        original_ip = ipaddress.ip_address(hostname)
    except ValueError:
        pass

    # Format the validated IP for use in the request URL.
    pinned_ip = ipaddress.ip_address(resolved_ip)

    if pinned_ip.version == 6:
        pinned_host = f"[{pinned_ip.compressed}]"
    else:
        pinned_host = pinned_ip.compressed

    if parsed.port is not None:
        pinned_host = f"{pinned_host}:{parsed.port}"

    # Replace only the network destination.
    pinned_url = urlunsplit((
        parsed.scheme,
        pinned_host,
        parsed.path or "/",
        parsed.query,
        ""
    ))

    # Preserve the original hostname in the HTTP Host header.
    if original_ip is not None and original_ip.version == 6:
        host_header = f"[{original_ip.compressed}]"
    else:
        host_header = hostname

    if parsed.port is not None:
        host_header = f"{host_header}:{parsed.port}"

    headers = {
        "User-Agent": "KnowviaAI-WebsiteCrawler/1.0",
        "Accept": "text/html",
        "Host": host_header
    }

    # Preserve the original hostname for HTTPS SNI and certificate
    # hostname verification when the original target was a domain.
    extensions = {}

    if parsed.scheme == "https" and original_ip is None:
        extensions["sni_hostname"] = hostname

    try:
        with httpx.Client(
            timeout=httpx.Timeout(15.0),
            follow_redirects=False,
            trust_env=False,
            headers={
                "User-Agent": "KnowviaAI-WebsiteCrawler/1.0",
                "Accept": "text/html"
            },
            limits=httpx.Limits(
                max_connections=5,
                max_keepalive_connections=2
            )
        ) as client:

            with client.stream(
                "GET",
                pinned_url,
                headers={"Host": host_header},
                extensions=extensions
            ) as response:

                if response.is_redirect:
                    raise ValueError(
                        "Website redirects are not supported"
                    )

                response.raise_for_status()

                content_type = response.headers.get(
                    "content-type", ""
                ).lower()

                if "text/html" not in content_type:
                    raise ValueError(
                        "The URL does not return an HTML page"
                    )

                content_length = response.headers.get(
                    "content-length"
                )

                if content_length:

                    try:
                        if int(content_length) > MAX_HTML_SIZE:
                            raise ValueError(
                                "Website page exceeds the 2 MB size limit"
                            )

                    except ValueError as exc:
                        if "exceeds" in str(exc):
                            raise

                        raise ValueError(
                            "Invalid website content length"
                        ) from exc

                content = bytearray()

                for chunk in response.iter_bytes():

                    content.extend(chunk)

                    if len(content) > MAX_HTML_SIZE:
                        raise ValueError(
                            "Website page exceeds the 2 MB size limit"
                        )

                encoding = response.encoding or "utf-8"

                return bytes(content).decode(
                    encoding,
                    errors="replace"
                )

    except ValueError:
        raise

    except httpx.HTTPError as exc:
        raise ValueError(
            "Unable to fetch website"
        ) from exc