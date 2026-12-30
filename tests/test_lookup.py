import unittest

from lookup import BibleStore, catalog, lookup_text
from markup import clean_esv
from parser import ParseError, parse_reference


class ParserTests(unittest.TestCase):
    def test_korean_and_english_forms(self):
        cases = {
            "요 1:1": (43, "ko", 1, 1, 1),
            "요1:1": (43, "ko", 1, 1, 1),
            "요한복음 1:1": (43, "ko", 1, 1, 1),
            "John 1:1": (43, "en", 1, 1, 1),
            "Jn 1:1": (43, "en", 1, 1, 1),
            "Jn. 1:1": (43, "en", 1, 1, 1),
            "1 John 1:9": (62, "en", 1, 9, 9),
            "I John 1:9": (62, "en", 1, 9, 9),
            "Jude 3": (65, "en", 1, 3, 3),
            "유 3": (65, "ko", 1, 3, 3),
        }
        for raw, expected in cases.items():
            parsed = parse_reference(raw)
            self.assertFalse(isinstance(parsed, ParseError), raw)
            self.assertEqual(
                (parsed.book, parsed.language, parsed.chapter, parsed.verse_start, parsed.verse_end),
                expected,
                raw,
            )

    def test_same_chapter_range(self):
        parsed = parse_reference("John 1:1 ~ 12")
        self.assertEqual((parsed.verse_start, parsed.verse_end), (1, 12))
        parsed = parse_reference("요한복음 1:1-12")
        self.assertEqual(parsed.language, "ko")

    def test_rejects_whole_chapter_and_cross_chapter(self):
        whole = parse_reference("John 1")
        self.assertIsInstance(whole, ParseError)
        cross = parse_reference("John 1:1-2:3")
        self.assertIsInstance(cross, ParseError)
        self.assertIn("chapter boundary", cross.reason)

    def test_mixed_language_reference(self):
        mixed = parse_reference("요 John 1:1")
        self.assertIsInstance(mixed, ParseError)


class MarkupTests(unittest.TestCase):
    def test_strips_markers_and_keeps_selah(self):
        raw = "<pb/><t><f>ⓐ</f> O LORD, </t><t>how many. <pb/><i>Selah</i> <pb/></t>"
        cleaned = clean_esv(raw)
        self.assertNotIn("<", cleaned)
        self.assertIn("Selah", cleaned)
        self.assertIn("O LORD,", cleaned)

    def test_empty_verse(self):
        self.assertEqual(clean_esv(""), "[This verse is omitted in the ESV.]")


class LookupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = BibleStore()

    @classmethod
    def tearDownClass(cls):
        cls.store.close()

    def test_single_verses_and_range(self):
        data = lookup_text(self.store, "요 1:1\nJohn 1:1\nJohn 1:1 ~ 12")
        lines = [item["line"] for item in data["results"]]
        self.assertTrue(lines[0].endswith("(요한복음 1:1)"))
        self.assertIn("태초에 말씀이 계시니라", lines[0])
        self.assertEqual(
            lines[1],
            "In the beginning was the Word, and the Word was with God, and the Word was God. (John 1:1)",
        )
        self.assertTrue(lines[2].startswith("(1) In the beginning was the Word"))
        self.assertTrue(lines[2].endswith("(John 1:1-12)"))
        self.assertNotIn("<", lines[2])
        self.assertTrue(data["mixed"])

    def test_omitted_verse_and_bad_reference(self):
        data = lookup_text(self.store, "John 5:4, 고후 13:14, John 1")
        self.assertEqual(
            data["results"][0]["line"],
            "[This verse is omitted in the ESV.] (John 5:4)",
        )
        self.assertFalse(data["results"][1]["ok"])
        self.assertIn("does not exist", data["results"][1]["error"])
        self.assertFalse(data["results"][2]["ok"])

    def test_markdown_lists_translations(self):
        data = lookup_text(self.store, "요 1:1, John 1:1")
        self.assertIn("(요한복음 1:1)", data["markdown"])
        self.assertIn("(John 1:1)", data["markdown"])
        self.assertTrue(data["markdown"].strip().endswith("개역개정, ESV"))

    def test_catalog_has_chapter_verse_counts(self):
        data = catalog(self.store)
        john_en = data["en"][42]
        john_ko = data["ko"][42]
        self.assertEqual(john_en["name"], "John")
        self.assertEqual(john_ko["name"], "요한복음")
        self.assertEqual(len(john_en["chapters"]), 21)
        self.assertEqual(john_en["chapters"][0], 51)
        self.assertEqual(data["en"][46]["chapters"][12], 14)
        self.assertEqual(data["ko"][46]["chapters"][12], 13)

    def test_selah_and_heading_survive(self):
        selah = lookup_text(self.store, "Psalm 3:2")["results"][0]["line"]
        self.assertIn("Selah", selah)
        self.assertNotIn("<", selah)
        heading = lookup_text(self.store, "1 Samuel 25:1")["results"][0]["line"]
        self.assertIn("David and Abigail", heading)


if __name__ == "__main__":
    unittest.main()
