"""Decode HTML character entities (named and numeric) to Unicode.

Only the HTML5 named entity set is handled, via :mod:`html.entities`. Numeric
references are decoded per the HTML spec: C1 control values in the 0x80-0x9F
range are remapped to their Windows-1252 equivalents, and code points that are
not valid Unicode scalar values (surrogates, > 0x10FFFF) or that are zero
become U+FFFD. This matches what browsers do and is the only sane choice for a
"decode HTML entities" function; a strict variant that raises on those inputs
would be a different library.
"""

from __future__ import annotations

import html.entities
import re

__all__ = ["decode", "decode_bytes", "EntityError"]


class EntityError(ValueError):
    """Raised when ``strict=True`` and an entity cannot be decoded."""


# Match ``&name;`` and ``&#digits;`` / ``&#xhex;``. The trailing semicolon is
# required: HTML5 also permits some legacy entities without one, but accepting
# them means ``&notit;`` silently becomes ``¬it;``, which is worse than
# being strict. Callers who need legacy behaviour can pre-process.
_ENTITY_RE = re.compile(
    r"&(?:(?P<named>[A-Za-z][A-Za-z0-9]*)|#(?P<num>[0-9]+)|#[xX](?P<hex>[0-9A-Fa-f]+));"
)

# The HTML5 spec maps numeric references in this range to the corresponding
# Windows-1252 characters rather than leaving them as C1 controls.
_C1_REMAP = {
    0x80: 0x20AC,  # EURO SIGN
    0x82: 0x201A,  # SINGLE LOW-9 QUOTATION MARK
    0x83: 0x0192,  # LATIN SMALL LETTER F WITH HOOK
    0x84: 0x201E,  # DOUBLE LOW-9 QUOTATION MARK
    0x85: 0x2026,  # HORIZONTAL ELLIPSIS
    0x86: 0x2020,  # DAGGER
    0x87: 0x2021,  # DOUBLE DAGGER
    0x88: 0x02C6,  # MODIFIER LETTER CIRCUMFLEX ACCENT
    0x89: 0x2030,  # PER MILLE SIGN
    0x8A: 0x0160,  # LATIN CAPITAL LETTER S WITH CARON
    0x8B: 0x2039,  # SINGLE LEFT-POINTING ANGLE QUOTATION MARK
    0x8C: 0x0152,  # LATIN CAPITAL LIGATURE OE
    0x8E: 0x017D,  # LATIN CAPITAL LETTER Z WITH CARON
    0x91: 0x2018,  # LEFT SINGLE QUOTATION MARK
    0x92: 0x2019,  # RIGHT SINGLE QUOTATION MARK
    0x93: 0x201C,  # LEFT DOUBLE QUOTATION MARK
    0x94: 0x201D,  # RIGHT DOUBLE QUOTATION MARK
    0x95: 0x2022,  # BULLET
    0x96: 0x2013,  # EN DASH
    0x97: 0x2014,  # EM DASH
    0x98: 0x02DC,  # SMALL TILDE
    0x99: 0x2122,  # TRADE MARK SIGN
    0x9A: 0x0161,  # LATIN SMALL LETTER S WITH CARON
    0x9B: 0x203A,  # SINGLE RIGHT-POINTING ANGLE QUOTATION MARK
    0x9C: 0x0153,  # LATIN SMALL LIGATURE OE
    0x9E: 0x017E,  # LATIN SMALL LETTER Z WITH CARON
    0x9F: 0x0178,  # LATIN CAPITAL LETTER Y WITH DIAERESIS
}


def _codepoint_to_char(cp: int, strict: bool, original: str) -> str:
    """Map a numeric code point to a character using HTML's replacement rules."""
    if cp in _C1_REMAP:
        cp = _C1_REMAP[cp]
    if cp == 0 or cp > 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
        if strict:
            raise EntityError(f"invalid numeric character reference: {original!r}")
        return "\uFFFD"
    return chr(cp)


def decode(text: str, strict: bool = False) -> str:
    """Decode HTML character entities in *text* to Unicode characters.

    Named entities must be from the HTML5 set (``&amp;``, ``&copy;``, ...).
    Numeric entities may be decimal (``&#38;``) or hexadecimal (``&#x26;``).
    A trailing semicolon is required in all cases.

    Unrecognised entities are left untouched by default. With ``strict=True``
    an :class:`EntityError` is raised instead, which is useful when you want
    to know that the input was not fully decoded.
    """
    if not isinstance(text, str):
        raise TypeError("decode() expects str, not " + type(text).__name__)

    def replace(match: "re.Match[str]") -> str:
        named = match.group("named")
        if named is not None:
            try:
                return html.entities.html5[named + ";"]
            except KeyError:
                if strict:
                    raise EntityError(f"unknown named entity: {match.group(0)!r}") from None
                return match.group(0)

        num = match.group("num")
        if num is not None:
            cp = int(num, 10)
        else:
            cp = int(match.group("hex"), 16)
        return _codepoint_to_char(cp, strict, match.group(0))

    return _ENTITY_RE.sub(replace, text)


def decode_bytes(data: bytes, encoding: str = "utf-8", strict: bool = False) -> str:
    """Decode *data* from *encoding* then decode any HTML entities in it.

    This is a convenience for the common case of reading an HTML file from
    disk. ``encoding`` defaults to UTF-8; pass ``"latin-1"`` for old pages
    that predate the web's move to UTF-8.
    """
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError("decode_bytes() expects bytes-like, not " + type(data).__name__)
    return decode(bytes(data).decode(encoding), strict=strict)
