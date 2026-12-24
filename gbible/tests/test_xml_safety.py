"""Untrusted module files must not be able to inject XML entities or SQL."""

import unittest


class XmlSafetyTests(unittest.TestCase):
    def test_doctype_is_refused(self):
        from gbible import xmlsafe
        payload = b'<!DOCTYPE x [<!ENTITY a "aaaa">]><x>&a;</x>'
        with self.assertRaises(ValueError):
            xmlsafe.parse_xml(payload)

    def test_doctype_is_refused_behind_leading_whitespace(self):
        # The old fixed 4096-byte head check missed exactly this case.
        from gbible import xmlsafe
        payload = (b" " * 5000
                   + b'<!DOCTYPE x [<!ENTITY a "aaaa">]><x>&a;</x>')
        with self.assertRaises(ValueError):
            xmlsafe.parse_xml(payload)

    def test_doctype_is_refused_behind_a_long_comment(self):
        from gbible import xmlsafe
        payload = (b"<!--" + b"p" * 5000 + b"-->"
                   b'<!DOCTYPE x [<!ENTITY a "aaaa">]><x>&a;</x>')
        with self.assertRaises(ValueError):
            xmlsafe.parse_xml(payload)

    def test_doctype_is_refused_in_utf16(self):
        from gbible import xmlsafe
        payload = '<?xml version="1.0" encoding="utf-16"?>' \
                  '<!DOCTYPE x [<!ENTITY a "aaaa">]><x>&a;</x>'.encode("utf-16")
        with self.assertRaises(ValueError):
            xmlsafe.parse_xml(payload)

    def test_ordinary_xml_with_leading_whitespace_still_parses(self):
        from gbible import xmlsafe
        root = xmlsafe.parse_xml(b" " * 5000 + b"<x>ok</x>")
        self.assertEqual(root.tag, "x")
        self.assertEqual(root.text, "ok")

    def test_ordinary_xml_still_parses(self):
        from gbible import xmlsafe
        root = xmlsafe.parse_xml(b"<x>ok</x>")
        self.assertEqual(root.tag, "x")
        self.assertEqual(root.text, "ok")

    def test_imported_database_identifiers_are_validated(self):
        from gbible.formats.esword import _ident
        self.assertEqual(_ident("details"), '"details"')
        with self.assertRaises(Exception):
            _ident("x; DROP TABLE unit")


if __name__ == "__main__":
    unittest.main()
