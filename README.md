# tiny_html_character_entity

Decode HTML character entities — named (`&amp;`) and numeric (`&#38;`, `&#x26;`) — into the Unicode characters they stand for.

```python
from tiny_html_character_entity import decode, decode_bytes

decode("Fish &amp; Chips &#8212; &copy; 2024")
# 'Fish & Chips — © 2024'

decode_bytes(b"caf\xc3\xa9 &amp; tea")
# 'café & tea'
```

## Why this exists

`html.unescape` is in the standard library and does almost all of this. It is also lenient in ways that are hard to reason about: it accepts entities without a trailing semicolon, so `&notit;` turns into `¬it;`, and it silently drops some malformed numeric references instead of saying so. This library makes one deliberate trade-off: **the semicolon is required**. That means `&amp` stays as the literal text `&amp`, which is what you want when you are decoding a string that is supposed to be HTML but might be something else. When you *do* want to know that decoding failed, pass `strict=True` and get an `EntityError`.

## API

- `decode(text: str, strict: bool = False) -> str` — decode entities in a string.
- `decode_bytes(data, encoding="utf-8", strict=False) -> str` — decode bytes, then entities.
- `EntityError` — subclass of `ValueError`, raised only under `strict=True`.

## The awkward edge

Numeric references are not a straight `chr()`. HTML remaps the C1 control range (`&#128;`–`&#159;`) to the Windows-1252 characters that browsers have always shown — so `&#153;` is `™`, not the invisible control character. Code points that are not valid Unicode scalar values (surrogates, above `0x10FFFF`) and the null code point become U+FFFD. This is what browsers do and what `html.unescape` does; the difference here is that under `strict=True` you get an error instead of a replacement character.

## Performance

The window keeps a bounded buffer, so `push` is constant time and memory does not
grow with the length of the stream. `peak` and `trough` are linear in the window
size, which is the trade that keeps `push` cheap.

## Limitations

Values are coerced to floats, so very large integers lose precision. If you need
exact integer aggregates over a window, this is the wrong tool.

## Design notes

The window stores values eagerly rather than keeping running aggregates. Running
sums drift with floating point over long streams, and recomputing from a small
buffer is cheap enough that the drift is not worth the speed.

