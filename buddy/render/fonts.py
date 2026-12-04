"""Fonts (bundled DejaVu) and fitting text into a width."""

from buddy.config import FONT_DIR

_fonts = {}


def font(size, bold=True, mono=False):
    key = (size, bold, mono)
    if key not in _fonts:
        from PIL import ImageFont
        name = "DejaVuSans" + ("Mono" if mono else "") + ("-Bold" if bold else "") + ".ttf"
        _fonts[key] = ImageFont.truetype(str(FONT_DIR / name), size)
    return _fonts[key]


def fit(d, text, f, width):
    if d.textlength(text, font=f) <= width:
        return text
    while text and d.textlength(text + "…", font=f) > width:
        text = text[:-1]
    return text + "…"
