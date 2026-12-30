import pytest

from app.services.website_parser import extract_website_content


def test_extract_title_and_content():

    html = """
    <html>
        <head>
            <title>Knowvia AI</title>
        </head>
        <body>
            <h1>Welcome to Knowvia</h1>
            <p>AI-powered business assistant.</p>
        </body>
    </html>
    """

    result = extract_website_content(html)

    assert result["title"] == "Knowvia AI"
    assert "Welcome to Knowvia" in result["content"]
    assert "AI-powered business assistant" in result["content"]


def test_remove_unwanted_html_elements():

    html = """
    <html>
        <head>
            <title>Example Website</title>
            <style>body { color: red; }</style>
        </head>
        <body>
            <nav>Navigation menu</nav>
            <header>Header content</header>
            <p>Important business information.</p>
            <script>alert('test');</script>
            <footer>Footer content</footer>
            <form>Login form</form>
            <iframe>Embedded content</iframe>
            <noscript>Fallback content</noscript>
            <svg><text>SVG content</text></svg>
        </body>
    </html>
    """

    result = extract_website_content(html)

    assert "Important business information" in result["content"]

    assert "Navigation menu" not in result["content"]
    assert "Header content" not in result["content"]
    assert "Footer content" not in result["content"]
    assert "alert" not in result["content"]
    assert "Login form" not in result["content"]
    assert "Embedded content" not in result["content"]
    assert "Fallback content" not in result["content"]
    assert "SVG content" not in result["content"]


def test_missing_title_returns_default():

    html = """
    <html>
        <body>
            <p>Business information.</p>
        </body>
    </html>
    """

    result = extract_website_content(html)

    assert result["title"] == "Untitled Page"
    assert "Business information" in result["content"]


@pytest.mark.parametrize(
    "html",
    ["", "   ", "\n\t"]
)
def test_empty_html_is_rejected(html):

    with pytest.raises(ValueError, match="empty"):
        extract_website_content(html)


def test_html_without_readable_content_is_rejected():

    html = """
    <html>
        <body>
            <script>alert('test');</script>
            <style>body { color: red; }</style>
        </body>
    </html>
    """

    with pytest.raises(ValueError, match="No readable text"):
        extract_website_content(html)


def test_html_content_is_limited_to_100000_characters():

    long_text = "A" * 110000

    html = f"""
    <html>
        <head><title>Large Page</title></head>
        <body><p>{long_text}</p></body>
    </html>
    """

    result = extract_website_content(html)

    assert len(result["content"]) == 100000