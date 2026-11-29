"""Authoritative morphology schemas and canonical feature decoding.

The decoder used to be a set of guessed letter-position tables: ``h`` meant
"hithpael" (it is hiphil), ``m`` meant "maqqef" (it is poel), ``T`` meant an
article (it is a particle in OSHB and an article in MACULA), and MACULA codes
were read with a Greek table that had no article, pronoun or "second" forms.

These tests pin the published tables and, just as importantly, the raw shapes
the importers really store: OSHB codes are H-prefixed, MACULA codes are bare,
Robinson and strongMorph codes keep their prefixes.  Synthetic prefixed codes
in earlier tests never exercised those real shapes.
"""

import os
import shutil
import tempfile
import unittest


def _scratch_home(test_case):
    home = tempfile.mkdtemp(prefix="gbible-schema-")
    test_case.addCleanup(shutil.rmtree, home, True)
    old = os.environ.get("GBIBLE_HOME")
    os.environ["GBIBLE_HOME"] = home

    def _restore():
        if old is None:
            os.environ.pop("GBIBLE_HOME", None)
        else:
            os.environ["GBIBLE_HOME"] = old
    test_case.addCleanup(_restore)
    return home


class SchemeDetectionTests(unittest.TestCase):
    def test_prefixes_and_bare_shapes(self):
        from gbible import morphs
        expected = {
            "HNcmsa": "oshb", "ANp": "oshb",
            "robinson:V-PPM-2S": "robinson",
            "strongMorph:TH8804": "strongmorph",
            "macula:V-AAI-3S": "macula",
            "proiel:V-PAI-3S": "proiel",
            "logos:V-RAI-3S": "logos",
            "V-AAI-3S": "macula", "N-NSM": "macula",
            "ADV-I": "macula", "PRT-N": "macula", "T-ASM": "macula",
            "J-NSM": "logos", "B-N": "macula", "RP-3NSM": "logos",
        }
        for code, scheme in expected.items():
            with self.subTest(code=code):
                self.assertEqual(morphs.detect_scheme(code), scheme)

    def test_canonical_scheme_labels(self):
        from gbible import morphs
        self.assertEqual(morphs.scheme_label("oshb"), "OSHB (Open Scriptures Hebrew)")
        self.assertEqual(morphs.scheme_label("robinson"), "Robinson Greek")
        self.assertEqual(morphs.scheme_label("strongmorph"), "strongMorph (Strong's)")
        self.assertEqual(morphs.scheme_label("macula"), "MACULA Greek")
        self.assertEqual(morphs.scheme_label("logos"), "Logos Greek Morphology")


class OSHBSchemaTests(unittest.TestCase):
    """Published OpenScriptures Hebrew Morphology Codes, not guessed letters."""

    def test_qal_perfect(self):
        from gbible import morphs
        f = morphs.decode("HVqp3ms")          # ברא, Gen 1:1
        self.assertEqual(f["scheme"], "oshb")
        self.assertEqual(f["pos"], "verb")
        self.assertEqual(f["conjugation"], "qal")
        self.assertEqual(f["conjugation_type"], "perfect")
        self.assertEqual(f["tense"], "perfect")
        self.assertEqual(f["person"], "third")
        self.assertEqual(f["gender"], "masculine")
        self.assertEqual(f["number"], "singular")

    def test_stems_are_the_published_ones(self):
        from gbible import morphs
        # h is hiphil, H hophal, t hithpael, m poel -- the old table had them
        # as hithpael/hithpael/Tirasha/maqqef.
        self.assertEqual(morphs.decode("HVhp3ms")["conjugation"], "hiphil")
        self.assertEqual(morphs.decode("HVHp3ms")["conjugation"], "hophal")
        self.assertEqual(morphs.decode("HVtp3ms")["conjugation"], "hithpael")
        self.assertEqual(morphs.decode("HVmp3ms")["conjugation"], "poel")
        self.assertEqual(morphs.decode("HVqp3ms")["conjugation"], "qal")

    def test_noun_type_gender_number_state(self):
        from gbible import morphs
        f = morphs.decode("HNcmsa")
        self.assertEqual(f["stem"], "common")
        self.assertEqual(f["gender"], "masculine")
        self.assertEqual(f["number"], "singular")
        self.assertEqual(f["state"], "absolute")
        self.assertEqual(morphs.decode("HNp")["stem"], "proper name")
        self.assertEqual(morphs.decode("HNcmpd")["state"], "determined")

    def test_particles_and_prefixes(self):
        from gbible import morphs
        self.assertEqual(morphs.decode("HTo")["particle_type"],
                         "direct object marker")
        self.assertEqual(morphs.decode("HTd/Ncmpa")["particles"],
                         ["definite article"])
        self.assertEqual(morphs.decode("HR/Ncfsa")["particles"],
                         ["preposition"])
        self.assertEqual(morphs.decode("HC/Vqw3ms")["particles"],
                         ["conjunction"])

    def test_participles_have_no_person(self):
        from gbible import morphs
        f = morphs.decode("HVqrmsa")
        self.assertIsNone(f["person"])
        self.assertEqual(f["mood"], "participle")
        self.assertEqual(f["participle"], "active participle")
        self.assertEqual(morphs.decode("HVqsmpa")["participle"],
                         "passive participle")

    def test_conjugation_types(self):
        from gbible import morphs
        self.assertEqual(morphs.decode("HVqp3ms")["tense"], "perfect")
        self.assertEqual(morphs.decode("HVqw3ms")["tense"],
                         "sequential imperfect")
        self.assertEqual(morphs.decode("HVqi3ms")["tense"], "imperfect")
        self.assertEqual(morphs.decode("HVqc")["tense"],
                         "infinitive construct")
        self.assertEqual(morphs.decode("HVqa")["tense"],
                         "infinitive absolute")


class GreekSchemaTests(unittest.TestCase):
    def test_macula_pos_tokens(self):
        from gbible import morphs
        # Real TSV values; the old table called T a particle, P a preposition
        # and failed to decode article/pronoun inflections altogether.
        self.assertEqual(morphs.decode("T-ASM")["pos"], "article")
        self.assertEqual(morphs.decode("T-ASM")["case"], "accusative")
        self.assertEqual(morphs.decode("P-GSM")["pos"], "pronoun")
        self.assertEqual(morphs.decode("R-NSM")["pos"], "pronoun")
        self.assertEqual(morphs.decode("PREP")["pos"], "preposition")
        self.assertEqual(morphs.decode("PRT-N")["particle_type"], "negative")

    def test_spelled_out_particles_are_not_read_as_cases(self):
        from gbible import morphs
        for code in ("PRT-N", "ADV-I", "ADV-N"):
            with self.subTest(code=code):
                f = morphs.decode(code)
                self.assertIsNone(f["case"])
        self.assertEqual(morphs.decode("ADV-I")["particle_type"], "indefinite")

    def test_verb_body_and_second_aorist(self):
        from gbible import morphs
        f = morphs.decode("V-2AAP-NSM")
        self.assertEqual(f["stem"], "second")
        self.assertEqual(f["tense"], "aorist")
        self.assertEqual(f["voice"], "active")
        self.assertEqual(f["mood"], "participle")
        self.assertEqual(f["case"], "nominative")
        self.assertEqual(f["number"], "singular")
        self.assertEqual(f["gender"], "masculine")
        self.assertEqual(morphs.decode("V-RPI-3S")["tense"], "perfect")
        self.assertEqual(morphs.decode("V-LAI-3S")["tense"], "pluperfect")
        self.assertEqual(morphs.decode("V-INI-3S")["voice"], "middle")
        self.assertEqual(morphs.decode("V-FDI-3S")["voice"], "middle")
        self.assertEqual(morphs.decode("V-AAN")["mood"], "infinitive")

    def test_degree_suffix_and_irregular_nouns(self):
        from gbible import morphs
        f = morphs.decode("A-NSF-S")
        self.assertEqual(f["degree"], "superlative")
        self.assertEqual(f["case"], "nominative")
        self.assertEqual(morphs.decode("N-PRI")["stem"],
                         "proper name (indeclinable)")

    def test_source_feature_table_covers_the_real_vocabulary(self):
        from gbible import morphs
        table = morphs.macula_features()
        self.assertGreater(len(table), 1000)
        # Irregular codes cannot be read from their letters; the resource
        # states these features explicitly and the table carries them.
        self.assertTrue(table["N-PRI"]["case"])
        self.assertEqual(morphs.decode("N-PRI")["case"], table["N-PRI"]["case"])
        self.assertEqual(morphs.decode("ADV-S")["case"], table["ADV-S"]["case"])
        self.assertEqual(morphs.detect_scheme("ADV"), "macula")
        self.assertEqual(morphs.detect_scheme("ARAM"), "macula")

    def test_robinson_and_strongmorph(self):
        from gbible import morphs
        self.assertEqual(morphs.decode("robinson:N-NSF")["case"], "nominative")
        self.assertEqual(morphs.decode("robinson:CONJ")["pos"], "conjunction")
        f = morphs.decode("strongMorph:TH8804")
        self.assertEqual(f["scheme"], "strongmorph")
        self.assertEqual(f["language"], "Hebrew")
        self.assertIsNone(f["pos"])          # never masquerade as an article
        self.assertEqual(f["stem"], "TH8804")

    def test_logos_greek_morphology_scheme(self):
        from gbible import morphs
        self.assertEqual(morphs.decode("logos:J-NSM")["pos"], "adjective")
        self.assertEqual(morphs.decode("logos:V-RAI-3S")["tense"], "perfect")
        self.assertEqual(morphs.decode("logos:V-LAI-3S")["tense"], "pluperfect")
        self.assertEqual(morphs.decode("logos:V-AUI-3S")["voice"],
                         "middle/passive")
        self.assertEqual(morphs.decode("logos:C-LN")["conjunction_type"],
                         "logical")
        self.assertEqual(morphs.decode("logos:B-N")["particle_type"], "negative")
        self.assertEqual(morphs.decode("logos:RP-3NSM")["pronoun_type"],
                         "personal")


class QueryIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.home = _scratch_home(self)
        from gbible import db, indexer, library, markup, morphq, study
        self.db, self.indexer, self.library = db, indexer, library
        self.markup, self.morphq, self.study = markup, morphq, study
        self.conn = db.connect()

    def _install(self, mid, rows):
        self.library.register(self.conn, id=mid, name=mid, type="Bible", v11n="KJV")
        idx = self.indexer.Indexer(mid)
        for key, book, chapter, verse, word, lemma, morph in rows:
            segs = list(self.markup.parse_osis(
                f'<w lemma="{lemma}" morph="{morph}">{word}</w>'))
            idx.add(self.indexer.UnitIn(key=key, label=f"{book} {chapter}:{verse}",
                                        segs=segs, book=book, chapter=chapter,
                                        verse=verse))
        idx.finalise()

    def _sample(self):
        # Bare MACULA codes, exactly as the TSV importer stores them.
        self._install("grc", [
            ("TST.1.1", "TST", 1, 1, "Suffer", "strong:G863", "V-AAI-3S"),
            ("TST.1.2", "TST", 1, 2, "word", "strong:G3056", "N-NSM"),
            ("TST.1.3", "TST", 1, 3, "created", "strong:H1254", "HVqp3ms"),
            ("TST.1.4", "TST", 1, 4, "being", "strong:G863", "V-PAP-NSM"),
        ])

    def test_scheme_filter_agrees_between_resolver_and_query(self):
        self._sample()
        for scheme in ("oshb", "macula"):
            with self.subTest(scheme=scheme):
                resolved = set(self.morphq.resolve_query(f"scheme={scheme}")["codes"])
                queried = {r["code"] for r in
                           self.morphq.query(scheme=scheme, limit=100)["results"]}
                self.assertTrue(resolved)
                self.assertEqual(resolved, queried)

    def test_cross_scheme_participle_query(self):
        self._sample()
        self._install("more", [("TST.2.1", "TST", 2, 1, "qal", "strong:H1254",
                                "HVqrmsa")])
        for q in ('morph:"mood=participle"', 'morph:"pos=verb mood=participle"'):
            with self.subTest(q=q):
                got = self.morphq.resolve_query(q.split(":", 1)[1].strip('"'))
                self.assertIn("V-PAP-NSM", got["codes"])
                self.assertIn("HVqrmsa", got["codes"])

    def test_study_scheme_labels_are_canonical(self):
        self._sample()
        got = self.study.morph_search(self.conn, "V-AAI-3S")
        self.assertEqual([s["scheme"] for s in got["schemes"]], ["MACULA Greek"])
        got = self.study.morph_search(self.conn, "HVqp3ms")
        self.assertEqual([s["scheme"] for s in got["schemes"]],
                         ["OSHB (Open Scriptures Hebrew)"])

    def test_decode_endpoint_carries_features_and_scheme(self):
        r = self.morphq.morph_decode("V-2AAP-NSM")
        self.assertTrue(r["ok"])
        self.assertEqual(r["scheme"], "macula")
        self.assertEqual(r["scheme_label"], "MACULA Greek")
        self.assertEqual(r["features"]["tense"], "aorist")
        self.assertEqual(r["features"]["mood"], "participle")


if __name__ == "__main__":
    unittest.main()
