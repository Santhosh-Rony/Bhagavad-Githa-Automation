from functools import cache
from pathlib import Path
from unicodedata import category, normalize

from fontTools.ttLib import TTFont
from PIL import ImageFont

from models import GitaPost


TELUGU_BOLD_FONT = str(Path(__file__).resolve().parent / "assets" / "NotoSansTelugu-Bold.ttf")
POSTER_TEXT_WIDTH = 720
SECTION_TITLE_SIZE = 40
CTA_MAX_LINES = 2

# The offsets apply only to the Sanskrit characters shared by these scripts.
_SHARED_SANSKRIT_CHARACTERS = (
    "ఁంఃఅఆఇఈఉఊఋఌఏఐఓఔ"
    "కఖగఘఙచఛజఝఞటఠడఢణతథదధనపఫబభమయరలళవశషసహ"
    "ఽాిీుూృౄేైోౌ్ౠౡౢౣ౦౧౨౩౪౫౬౭౮౯"
)
_SANSKRIT_TO_TELUGU = {
    ord(letter) + offset: letter
    for offset in (0x0900 - 0x0C00, 0x0C80 - 0x0C00)
    for letter in _SHARED_SANSKRIT_CHARACTERS
}
_SANSKRIT_TO_TELUGU[ord("ॐ")] = "ఓం"

_LAYOUT_CHARACTERS = frozenset(map(ord, "\n\u200c\u200d"))
_SLOKA_CHARACTERS = (
    frozenset(range(0x0C00, 0x0C80))
    | frozenset(map(ord, " 0123456789.-।॥|\u00a0"))
    | _LAYOUT_CHARACTERS
)
_CTA_CHARACTERS = frozenset(range(0x0C00, 0x0C80)) | frozenset(map(ord, " ,?\u200c\u200d"))
_PLACEHOLDERS = frozenset(map(ord, "\u25a0\u25a1\ufffd"))


@cache
def _font_characters() -> frozenset[int]:
    with TTFont(TELUGU_BOLD_FONT) as font:
        glyphs = frozenset(
            codepoint for codepoint, glyph in font.getBestCmap().items()
            if glyph != ".notdef"
        )
    return (glyphs | _LAYOUT_CHARACTERS) - _PLACEHOLDERS


def _normalize_text(text: str) -> str:
    return normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> str:
    """Wrap text at word boundaries, preserving the original line breaks."""
    wrapped_lines = []
    for paragraph in text.split("\n"):
        current_line = []
        for word in paragraph.split(" "):
            if not word:
                continue
            current_line.append(word)
            left, _, right, _ = font.getbbox(" ".join(current_line))
            if right - left > max_width and len(current_line) > 1:
                current_line.pop()
                wrapped_lines.append(" ".join(current_line))
                current_line = [word]
        if current_line:
            wrapped_lines.append(" ".join(current_line))
    return "\n".join(wrapped_lines)


@cache
def _cta_preview_font() -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(TELUGU_BOLD_FONT, SECTION_TITLE_SIZE)


def wrap_cta(text: str, font: ImageFont.FreeTypeFont) -> str:
    wrapped = wrap_text(text, font, POSTER_TEXT_WIDTH)
    lines = wrapped.splitlines()
    if len(lines) > CTA_MAX_LINES or any(font.getbbox(line)[2] > POSTER_TEXT_WIDTH for line in lines):
        raise ValueError(f"CTA must fit within {CTA_MAX_LINES} lines on the poster")
    return wrapped


def _validate_characters(text: str, field: str, allowed: frozenset[int]) -> None:
    unsupported = set(map(ord, text)) - allowed
    if unsupported:
        codes = ", ".join(f"U+{codepoint:04X}" for codepoint in sorted(unsupported))
        raise ValueError(f"{field} contains unsupported characters: {codes}")


def prepare_reel_text(post: GitaPost) -> GitaPost:
    """Prepare Gemini's on-image text and reject characters the poster cannot draw."""
    font_characters = _font_characters()
    sloka = _normalize_text(post.sloka).translate(_SANSKRIT_TO_TELUGU)
    _validate_characters(sloka, "sloka", font_characters & _SLOKA_CHARACTERS)
    if not any("\u0c05" <= letter <= "\u0c39" and category(letter) == "Lo" for letter in sloka):
        raise ValueError("Sloka must contain Telugu letters")

    artha = _normalize_text(post.artha)
    teaching = [_normalize_text(point).strip("- •* ") for point in post.teaching]
    _validate_characters(artha, "artha", font_characters)
    for point in teaching:
        _validate_characters(point, "teaching", font_characters)

    cta = _normalize_text(post.cta).strip()
    _validate_characters(cta, "cta", font_characters & _CTA_CHARACTERS)
    if cta.count("?") != 1 or not cta.endswith("?") or not any(category(letter) == "Lo" for letter in cta):
        raise ValueError("CTA must be one Telugu question ending in '?'")
    wrap_cta(cta, _cta_preview_font())

    return post.model_copy(update={"sloka": sloka, "artha": artha, "teaching": teaching, "cta": cta})
