from __future__ import annotations
import json, re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECKS = {
    "PHYSICAL_HEALTH_CARDS": ("ap-psychology-unit-5-physical-health.studydeck.json",
                              "ap_psych:unit_5_physical_health", 35,
                              ("General Adaptation Syndrome (GAS)", "Tend-and-Befriend Theory", "Eustress",
                               "Problem-Focused Coping", "Posttraumatic Growth", "Six Categories of Virtues")),
    "MENTAL_DISORDERS_CARDS": ("ap-psychology-unit-5-mental-health-disorders.studydeck.json",
                               "ap_psych:unit_5_mental_health_disorders", 88,
                               ("Diathesis-Stress Model", "Bipolar II Disorder", "Negative Symptoms",
                                "Cluster B Personality Disorders", "The 3 Ds of Abnormal Behavior")),
    "MENTAL_TREATMENTS_CARDS": ("ap-psychology-unit-5-mental-health-treatments.studydeck.json",
                                "ap_psych:unit_5_mental_health_treatments", 40,
                                ("Eclectic Approach", "Systematic Desensitization", "Nonmaleficence",
                                 "Electroconvulsive Therapy (ECT)", "Transference")),
    "MENTAL_MEDICATIONS_CARDS": ("ap-psychology-unit-5-mental-health-medications.studydeck.json",
                                 "ap_psych:unit_5_mental_health_medications", 13,
                                 ("Lithium", "Reuptake Inhibitor", "Benzodiazepines", "Atypical Antipsychotics",
                                  "Tardive Dyskinesia", "Stimulants (for ADHD)")),
}


class Unit5DeckTests(unittest.TestCase):
    def test_embedded_exports_match_and_cards_are_concise(self):
        source = (ROOT / "src/skystudee.html").read_text()
        all_ids = set()
        for const, (filename, deck_id, count, terms) in DECKS.items():
            with self.subTest(deck=deck_id):
                export = json.loads((ROOT / "decks" / filename).read_text())
                embedded = re.search(rf"const {const} = (\[.*?\]);\n", source, re.S)
                self.assertIsNotNone(embedded)
                self.assertEqual(json.loads(embedded.group(1)), export["cards"])
                self.assertEqual((export["format"], export["version"], export["deckId"], export["unitName"]),
                                 ("StudyCardsDeck", 1, deck_id, "Unit 5"))
                cards = export["cards"]
                self.assertEqual(len(cards), count)
                self.assertEqual(len({c["id"] for c in cards}), len(cards))
                self.assertTrue(all(c["front"].strip() and c["back"].strip() and "|" not in c["id"] for c in cards))
                self.assertTrue(all(len(re.findall(r"[\w’'-]+", c["back"])) <= 14 for c in cards))
                fronts = {c["front"] for c in cards}
                for term in terms:
                    self.assertIn(term, fronts)
                if deck_id != "ap_psych:unit_5_physical_health":
                    self.assertFalse(all_ids & {c["id"] for c in cards}, "a card ID is in two Mental Health decks")
                    all_ids |= {c["id"] for c in cards}

    def test_schema_19_20_upgrades(self):
        s = (ROOT / "src/skystudee.html").read_text()
        self.assertIn("const APP_VERSION = 20;", s)
        self.assertIn("trimMedicationsDeckForUpgrade(target, saved.version);", s)
        self.assertIn('const RETIRED_MENTAL_HEALTH_DECK_ID = "ap_psych:unit_5_mental_health";', s)
        self.assertIn('const RETIRED_POETRY_DECK_IDS = ["english:poetry_movements", "english:poetry_poems"];', s)
        for call in ("seedUnit5DecksForUpgrade(target, saved.version);",
                     "splitMentalHealthDeckForUpgrade(target, saved.version);",
                     "retirePoetryDecksForUpgrade(target, saved.version);"):
            self.assertIn(call, s)
        self.assertNotIn("POETRY_MOVEMENTS_CARDS", s)
        self.assertFalse(list((ROOT / "decks").glob("english-poetry-*")))


if __name__ == "__main__":
    unittest.main()
