import re

from bs4 import BeautifulSoup


def extract_website_content(html: str) -> dict[str, str]:
    """
    Extract the page title and readable text from website HTML.
    """

    if not html or not html.strip():
        raise ValueError("Website HTML content is empty")

    soup = BeautifulSoup(html, "html.parser")

    # Extract the page title.
    title = soup.title.get_text(" ", strip=True) if soup.title else "Untitled Page"

    # Remove elements that usually do not contain useful page content.
    unwanted_tags = [
        "script",
        "style",
        "nav",
        "footer",
        "header",
        "noscript",
        "svg",
        "form",
        "iframe"
    ]

    for tag in soup.find_all(unwanted_tags):
        tag.decompose()

    # Extract readable text.
    text = soup.get_text(separator=" ", strip=True)

    # Normalize extra whitespace.
    text = re.sub(r"\s+", " ", text).strip()

    # Keep content within a reasonable processing limit.
    text = text[:100_000]

    if not text:
        raise ValueError("No readable text found on the webpage")

    return {
        "title": title,
        "content": text
    }