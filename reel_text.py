from functools import cache
from pathlib import Path
from unicodedata import category, normalize

from fontTools.ttLib import TTFont

from models import GitaPost


TELUGU_BOLD_FONT = str(Path(__file__).resolve().parent / "assets" / "NotoSansTelugu-Bold.ttf")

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

    return post.model_copy(update={"sloka": sloka, "artha": artha, "teaching": teaching})
