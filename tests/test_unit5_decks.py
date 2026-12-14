from __future__ import annotations
import json, re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECKS = {
    "PHYSICAL_HEALTH_CARDS": ("ap-psychology-unit-5-physical-health.studydeck.json",
                              "ap_psych:unit_5_physical_health", 35,
                              ("General Adaptation Syndrome (GAS)", "Tend-and-Befriend Theory", "Eustress",
                               "Problem-Focused Coping", "Posttraumatic Growth", "Six Categories of Virtues")),
    "MENTAL_HEALTH_CARDS": ("ap-psychology-unit-5-mental-health.studydeck.json",
                            "ap_psych:unit_5_mental_health", 140,
                            ("Diathesis-Stress Model", "Bipolar II Disorder", "Negative Symptoms",
                             "Cluster B Personality Disorders", "Systematic Desensitization", "Tardive Dyskinesia",
                             "Electroconvulsive Therapy (ECT)")),
}


class Unit5DeckTests(unittest.TestCase):
    def test_embedded_exports_match_and_cards_are_concise(self):
        source = (ROOT / "src/skystudee.html").read_text()
        for const, (filename, deck_id, count, terms) in DECKS.items():
            with self.subTest(deck=deck_id):
                export = json.loads((ROOT / "decks" / filename).read_text())
                embedded = re.search(rf"const {const} = (\[.*?\]);\n", source, re.S)
                self.assertIsNotNone(embedded)
                self.assertEqual(json.loads(embedded.group(1)), export["cards"])
                self.assertEqual(export["format"], "StudyCardsDeck")
                self.assertEqual(export["version"], 1)
                self.assertEqual(export["deckId"], deck_id)
                self.assertEqual(export["unitName"], "Unit 5")
                cards = export["cards"]
                self.assertEqual(len(cards), count)
                self.assertEqual(len({c["id"] for c in cards}), len(cards))
                self.assertTrue(all(c["front"].strip() and c["back"].strip() and "|" not in c["id"] for c in cards))
                self.assertTrue(all(len(re.findall(r"[\w’'-]+", c["back"])) <= 14 for c in cards))
                fronts = {c["front"] for c in cards}
                for term in terms:
                    self.assertIn(term, fronts)

    def test_schema_18_seeds_once_into_unit_5(self):
        s = (ROOT / "src/skystudee.html").read_text()
        self.assertIn("const APP_VERSION = 18;", s)
        self.assertIn("function seedUnit5DecksForUpgrade", s)
        self.assertIn("seedUnit5DecksForUpgrade(target, saved.version);", s)
        self.assertIn('bundledUnit(target, psych.id, "Unit 5")', s)


if __name__ == "__main__":
    unittest.main()
