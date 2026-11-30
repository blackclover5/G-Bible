"""Untrusted module files must not be able to inject XML entities or SQL."""

import unittest


class XmlSafetyTests(unittest.TestCase):
    def test_doctype_is_refused(self):
        from gbible import xmlsafe
        payload = b'<!DOCTYPE x [<!ENTITY a "aaaa">]><x>&a;</x>'
        with self.assertRaises(ValueError):
            xmlsafe.parse_xml(payload)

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
