import unittest

from tiny_html_character_entity import EntityError, decode, decode_bytes


class TestDecodeNamed(unittest.TestCase):
    def test_basic_named(self):
        self.assertEqual(decode("Fish &amp; Chips"), "Fish & Chips")

    def test_lt_gt_quot(self):
        self.assertEqual(decode("&lt;a&gt;&quot;x&quot;"), '<a>"x"')

    def test_named_without_semicolon_is_left_alone(self):
        # We deliberately require the semicolon; legacy bare entities are not
        # decoded because they make ambiguous inputs ambiguous.
        self.assertEqual(decode("&amp and &amp;"), "&amp and &")

    def test_unknown_named_is_preserved(self):
        self.assertEqual(decode("&nope; stays"), "&nope; stays")

    def test_unknown_named_strict_raises(self):
        with self.assertRaises(EntityError):
            decode("&nope;", strict=True)

    def test_multichar_named_entity(self):
        # &NotEqualTilde; expands to two code points.
        self.assertEqual(decode("&NotEqualTilde;"), "\u2242\u0338")

    def test_amp_is_case_sensitive(self):
        # &AMP; is a valid HTML5 name, &Amp; is not.
        self.assertEqual(decode("&AMP;"), "&")
        self.assertEqual(decode("&Amp;"), "&Amp;")


class TestDecodeNumeric(unittest.TestCase):
    def test_decimal(self):
        self.assertEqual(decode("&#38;"), "&")

    def test_hex_lower(self):
        self.assertEqual(decode("&#x26;"), "&")

    def test_hex_upper(self):
        self.assertEqual(decode("&#X26;"), "&")

    def test_astral_plane(self):
        self.assertEqual(decode("&#x1F600;"), "\U0001F600")

    def test_c1_remap(self):
        # 0x99 is the C1 control for TM; HTML maps it to U+2122.
        self.assertEqual(decode("&#153;"), "\u2122")

    def test_null_becomes_replacement(self):
        self.assertEqual(decode("&#0;"), "\uFFFD")

    def test_out_of_range_becomes_replacement(self):
        self.assertEqual(decode("&#x110000;"), "\uFFFD")

    def test_surrogate_becomes_replacement(self):
        self.assertEqual(decode("&#xD800;"), "\uFFFD")

    def test_invalid_numeric_strict_raises(self):
        with self.assertRaises(EntityError):
            decode("&#0;", strict=True)

    def test_empty_digits_is_not_an_entity(self):
        self.assertEqual(decode("&#;"), "&#;")


class TestDecodeMisc(unittest.TestCase):
    def test_no_entities(self):
        self.assertEqual(decode("plain text"), "plain text")

    def test_empty_string(self):
        self.assertEqual(decode(""), "")

    def test_adjacent_entities(self):
        self.assertEqual(decode("&amp;&lt;&#62;"), "&< >".replace(" ", ""))

    def test_double_escaping_only_decoded_once(self):
        # &amp;amp; -> &amp; (one pass, not two).
        self.assertEqual(decode("&amp;amp;"), "&amp;")

    def test_non_str_raises(self):
        with self.assertRaises(TypeError):
            decode(b"&amp;")


class TestDecodeBytes(unittest.TestCase):
    def test_utf8_default(self):
        self.assertEqual(decode_bytes(b"caf\xc3\xa9 &amp; tea"), "caf\u00e9 & tea")

    def test_latin1(self):
        self.assertEqual(decode_bytes(b"caf\xe9", encoding="latin-1"), "caf\u00e9")

    def test_bytearray_accepted(self):
        self.assertEqual(decode_bytes(bytearray(b"&amp;")), "&")

    def test_non_bytes_raises(self):
        with self.assertRaises(TypeError):
            decode_bytes("&amp;")


if __name__ == "__main__":
    unittest.main()
