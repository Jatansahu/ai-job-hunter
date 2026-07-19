from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# The base-14 PDF fonts (Helvetica, etc.) don't include characters like the
# Indian Rupee sign (₹), so a bundled Unicode TTF is registered instead.
FONTS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "resume" / "fonts"
PDF_FONT_REGULAR = "DejaVuSans"
PDF_FONT_BOLD = "DejaVuSans-Bold"

_fonts_registered = False


def register_pdf_fonts() -> None:
    """Register the bundled Unicode fonts with reportlab. Safe to call repeatedly."""
    global _fonts_registered
    if _fonts_registered:
        return

    pdfmetrics.registerFont(TTFont(PDF_FONT_REGULAR, str(FONTS_DIR / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont(PDF_FONT_BOLD, str(FONTS_DIR / "DejaVuSans-Bold.ttf")))
    _fonts_registered = True
