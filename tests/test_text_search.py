"""Shared accent-, case- and width-insensitive search key."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "soskuska"))
import help_content
import study_queries
from storage import Store
from text_search import fold, matches


class FoldTests(unittest.TestCase):
    def test_accents_case_and_width_fold_in_all_four_languages(self):
        self.assertTrue(matches("cesky", "Český jazyk"))
        self.assertTrue(matches("ČESKÝ", "cesky jazyk"))
        self.assertTrue(matches("ulozit", "Uložit"))
        self.assertTrue(matches("lahky", "Ľahký príklad"))
        self.assertTrue(matches("ёлка", "Елка"))
        self.assertTrue(matches("ＡＢＣ", "abc"))
        self.assertTrue(matches("strasse", "Straße"))
        self.assertFalse(matches("cesky", "Slovenský"))

    def test_precomposed_and_decomposed_input_match(self):
        self.assertEqual(fold("é"), fold("é"))
        self.assertTrue(matches("Těst", "těst"))

    def test_blank_query_matches_everything_and_is_trimmed(self):
        self.assertTrue(matches("   ", "anything"))
        self.assertTrue(matches("  ulozit ", "Uložit"))

    def test_help_keeps_its_label_markers_folded(self):
        self.assertEqual(help_content.fold("Nastavení **Uložit**"), "nastaveni ulozit")


class StoreSearchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = Store(Path(temp.name) / "search.sqlite3")
        self.addCleanup(self.store.close)
        self.sid = self.store.create_subject("Čeština")

    def test_flashcard_search_ignores_accents(self):
        deck = self.store.create_deck(self.sid, "Slovíčka")
        self.store.create_flashcard(deck, "Příliš žluťoučký kůň", "Úpěl ďábelské ódy")
        self.store.create_flashcard(deck, "Other", "Card")
        self.assertEqual(len(self.store.flashcards(deck, "zlutoucky")), 1)
        self.assertEqual(len(self.store.flashcards(deck, "DABELSKE")), 1)
        self.assertEqual(len(self.store.flashcards(deck, "")), 2)

    def test_mcp_question_search_ignores_accents(self):
        self.store.create_question(self.sid, "Kdo napsal Babičku?", ["Němcová", "Čapek", "Hašek", "Neruda"], 0)
        result = study_queries.find_questions(self.store, self.sid, query="babicku")
        self.assertEqual(result["returned"], 1)


if __name__ == "__main__":
    unittest.main()
