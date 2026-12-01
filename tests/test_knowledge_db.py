"""Integration tests only against the explicit disposable CI database."""
import os
import unittest
from unittest.mock import patch

@unittest.skipUnless(os.environ.get("CLAIM_KB_TEST_DB") == "1", "disposable database opt-in required")
class KnowledgeDatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import storage, knowledge
        storage.initialize()
        knowledge.initialize()

    def test_lexical_search_seed_and_link(self):
        import knowledge as kb, storage
        case_id = storage.create_case("TEST ONLY", "TEST")
        rows = kb.lexical_search("기왕증 기여도")
        self.assertTrue(rows)
        self.assertIn("2006다49703", rows[0]["title"])
        kb.attach_reference(case_id, rows[0]["chunk_id"])
        kb.attach_reference(case_id, rows[0]["chunk_id"])
        self.assertEqual(len(kb.case_references(case_id)), 1)
        self.assertFalse(kb.ingest(kb.SEEDS[0]))

    def test_policy_date(self):
        import knowledge as kb
        r = {"source_key":"test:policy","kind":"policy","title":"TEST 애완보험",
             "source_url":"https://example.org/public-test","rights":"authorized",
             "body":"가상검증 약관", "insurer":"TEST", "product_name":"TEST",
             "effective_from":"2020-01-01","effective_to":"2020-12-31"}
        kb.ingest(r)
        self.assertTrue(kb.lexical_search("가상검증","policy","2020-06-01"))
        self.assertFalse(kb.lexical_search("가상검증","policy","2021-06-01"))

    @patch("knowledge._embed")
    def test_pgvector_mock_embeddings(self, embed):
        import knowledge as kb
        embed.return_value = "[" + ",".join(["1"] + ["0"]*1535) + "]"
        kb.index_vectors()
        self.assertTrue(kb.vector_ready())
        self.assertTrue(kb.vector_search("기왕증"))
