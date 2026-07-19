import html as html_lib

from bs4 import BeautifulSoup


def strip_html(content: str) -> str:
    """Convert (possibly HTML-entity-escaped) HTML into plain text.

    Some ATS APIs return job description HTML with its entities escaped again
    (e.g. "&lt;h2&gt;" instead of "<h2>"), so entities are unescaped before tags
    are stripped.
    """
    if not content:
        return ""

    unescaped = html_lib.unescape(content)
    return BeautifulSoup(unescaped, "html.parser").get_text(separator=" ").strip()
